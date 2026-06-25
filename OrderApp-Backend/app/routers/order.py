from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime
import time
import json

from .. import schemas, models
from ..config import settings
from ..dependencies import get_db, get_current_user
from ..ingredients import calculate_order_ingredient_shortages
from ..notifications import deliver_reserved_subscription, reserve_subscription
from ..wechat import is_order_confirmation_notification_configured

router = APIRouter(prefix="/order", tags=["Order"])


def build_order_item_schema(order_item: models.OrderItem):
    return schemas.OrderItemSchema(
        productId=order_item.product_id,
        productName=order_item.product_name,
        specName=order_item.spec_name,
        properties=json.loads(order_item.properties) if order_item.properties else [],
        price=order_item.price,
        quantity=order_item.quantity
    )


def build_order_schema(order: models.Order, db: Session | None = None):
    return schemas.OrderDetailSchema(
        orderId=order.id,
        orderNo=order.order_no,
        totalAmount=order.total_amount,
        status=order.status,
        createdAt=order.created_at.strftime("%Y-%m-%d %H:%M:%S") if order.created_at else "",
        remark=order.remark or "",
        items=[build_order_item_schema(item) for item in order.items],
        ingredientShortages=calculate_order_ingredient_shortages(db, order) if db else [],
        merchantConfirmed=bool(order.merchant_confirmed_at),
        merchantConfirmedAt=(
            order.merchant_confirmed_at.strftime("%Y-%m-%d %H:%M:%S")
            if order.merchant_confirmed_at else ""
        ),
    )

@router.post("/submit", response_model=schemas.ResponseModel)
def submit_order(
    req: schemas.OrderSubmitRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user),
):
    if not req.items:
        raise HTTPException(status_code=400, detail="购物车为空，无法下单")

    product_ids = list({item.productId for item in req.items})
    products = db.query(models.Product).filter(models.Product.id.in_(product_ids)).all()
    product_map = {product.id: product for product in products}

    missing_product_ids = [product_id for product_id in product_ids if product_id not in product_map]
    if missing_product_ids:
        raise HTTPException(status_code=400, detail=f"商品不存在: {missing_product_ids}")

    order_items = []
    calculated_total = 0.0
    for item in req.items:
        if item.quantity <= 0:
            raise HTTPException(status_code=400, detail=f"商品数量非法: {item.productName}")

        product = product_map[item.productId]
        spec = next((spec for spec in product.specs if spec.name == item.specName), None)
        if not spec:
            raise HTTPException(status_code=400, detail=f"商品规格不存在: {product.name} - {item.specName}")

        expected_unit_price = round(spec.price, 2)
        submitted_unit_price = round(item.price, 2)
        if submitted_unit_price != expected_unit_price:
            raise HTTPException(
                status_code=400,
                detail=f"商品价格已变更，请刷新后重试: {product.name}"
            )

        calculated_total += expected_unit_price * item.quantity
        order_items.append(
            models.OrderItem(
                product_id=product.id,
                product_name=product.name,
                spec_name=spec.name,
                properties=json.dumps(item.properties, ensure_ascii=False),
                price=expected_unit_price,
                quantity=item.quantity
            )
        )

    calculated_total = round(calculated_total, 2)
    submitted_total = round(req.totalAmount, 2)
    if submitted_total != calculated_total:
        raise HTTPException(status_code=400, detail="订单金额校验失败，请重新下单")

    order_no = f"ORD{datetime.now().strftime('%Y%m%d%H%M%S%f')}{user_id:04d}"

    try:
        new_order = models.Order(
            order_no=order_no,
            user_id=user_id,
            total_amount=calculated_total,
            remark=(req.remark or "").strip(),
            status="completed"
        )
        db.add(new_order)
        db.flush()

        for order_item in order_items:
            order_item.order_id = new_order.id
            db.add(order_item)

        db.commit()
        db.refresh(new_order)
    except Exception:
        db.rollback()
        raise

    if user_id != settings.ADMIN_USER_ID:
        subscription_id = reserve_subscription(db, new_order.id)
        if subscription_id:
            background_tasks.add_task(deliver_reserved_subscription, subscription_id)

    return schemas.ResponseModel(
        msg="支付成功",
        data=schemas.OrderSubmitData(
            orderId=order_no,
            orderNo=order_no,
            status="completed",
            payParams=schemas.PayParams(
                timeStamp=str(int(time.time())),
                nonceStr="mock_nonce_str",
                package="prepay_id=mock_prepay_id",
                signType="RSA",
                paySign="mock_pay_sign"
            )
        )
    )

@router.get("/list", response_model=schemas.ResponseModel)
def get_order_list(status: str = None, page: int = 1, size: int = 10, db: Session = Depends(get_db), user_id: int = Depends(get_current_user)):
    query = db.query(models.Order).filter(models.Order.user_id == user_id)
    if status:
        query = query.filter(models.Order.status == status)
    
    orders = query.order_by(models.Order.created_at.desc()).offset((page - 1) * size).limit(size).all()

    return schemas.ResponseModel(data=[build_order_schema(order, db) for order in orders])


@router.get("/detail", response_model=schemas.ResponseModel)
def get_order_detail(orderNo: str, db: Session = Depends(get_db), user_id: int = Depends(get_current_user)):
    order = (
        db.query(models.Order)
        .filter(models.Order.order_no == orderNo, models.Order.user_id == user_id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=404, detail="订单不存在")

    return schemas.ResponseModel(data=build_order_schema(order, db))


@router.get("/confirmation-notifications/config", response_model=schemas.ResponseModel)
def get_confirmation_notification_config(
    _user_id: int = Depends(get_current_user),
):
    configured = is_order_confirmation_notification_configured()
    return schemas.ResponseModel(data={
        "configured": configured,
        "templateId": settings.WECHAT_CONFIRM_TEMPLATE_ID if configured else "",
    })


@router.post("/confirmation-notifications/subscriptions", response_model=schemas.ResponseModel)
def create_order_confirmation_subscription(
    req: schemas.OrderConfirmationSubscriptionCreate,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user),
):
    if not is_order_confirmation_notification_configured():
        raise HTTPException(status_code=400, detail="订单确认通知模板未配置")
    if not req.accepted:
        raise HTTPException(status_code=400, detail="用户未授权订单确认通知")

    order = (
        db.query(models.Order)
        .filter(models.Order.order_no == req.orderNo, models.Order.user_id == user_id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=404, detail="订单不存在")

    if order.merchant_confirmed_at:
        return schemas.ResponseModel(data={
            "status": "confirmed",
            "orderNo": order.order_no,
        })

    subscription = (
        db.query(models.OrderConfirmationSubscription)
        .filter(
            models.OrderConfirmationSubscription.order_id == order.id,
            models.OrderConfirmationSubscription.user_id == user_id,
            models.OrderConfirmationSubscription.status.in_(["available", "reserved"]),
        )
        .first()
    )
    if not subscription:
        subscription = models.OrderConfirmationSubscription(
            user_id=user_id,
            order_id=order.id,
            status="available",
        )
        db.add(subscription)
        db.commit()
        db.refresh(subscription)

    return schemas.ResponseModel(data={
        "subscriptionId": subscription.id,
        "status": subscription.status,
        "orderNo": order.order_no,
    })
