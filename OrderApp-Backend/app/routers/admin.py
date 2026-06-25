from pathlib import Path
from datetime import datetime

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import models, schemas
from ..config import settings
from ..dependencies import get_admin_user, get_authenticated_user, get_db
from ..image_uploads import save_uploaded_image
from ..ingredients import (
    build_fridge_product_recommendations,
    serialize_fridge_item,
    serialize_product_ingredient,
)
from ..notifications import (
    deliver_order_confirmation_subscription,
    reserve_order_confirmation_subscription,
)
from ..routers.order import build_order_schema
from ..wechat import is_order_notification_configured

router = APIRouter(prefix="/admin", tags=["Admin"])

MENU_IMAGE_DIR = Path(__file__).resolve().parents[2] / "static" / "images" / "menu"
UPLOAD_DIR = MENU_IMAGE_DIR / "uploads"
DEFAULT_MENU_IMAGE = "/images/menu/dog-placeholder.png"


def build_admin_order_schema(order: models.Order, user: models.User, db: Session | None = None):
    order_data = build_order_schema(order, db).model_dump()
    return schemas.AdminOrderSchema(
        **order_data,
        userId=user.id,
        userNickname=user.nickname or f"微信用户#{user.id}",
    )


def serialize_product(product: models.Product):
    return {
        "id": product.id,
        "categoryId": product.category_id,
        "name": product.name,
        "description": product.description,
        "image": product.image,
        "monthlySales": product.monthly_sales,
        "specs": [{"name": spec.name, "price": spec.price} for spec in product.specs],
        "propertyGroups": [
            {
                "name": group.name,
                "options": [{"name": option.name, "price": option.price} for option in group.options],
            }
            for group in product.property_groups
        ],
    }


def save_menu_image(file: UploadFile):
    return save_uploaded_image(file, UPLOAD_DIR, "/images/menu/uploads")


def get_or_create_category(db: Session, category_id: str, category_name: str | None = None):
    category_id = (category_id or "").strip()
    if not category_id:
        raise HTTPException(status_code=400, detail="categoryId 不能为空")

    category = db.query(models.Category).filter(models.Category.id == category_id).first()
    if category:
        return category

    next_sort = (db.query(func.max(models.Category.sort_order)).scalar() or 0) + 1
    category = models.Category(
        id=category_id,
        name=(category_name or category_id).strip(),
        sort_order=next_sort,
    )
    db.add(category)
    db.flush()
    return category


def get_default_image(category_id: str):
    return DEFAULT_MENU_IMAGE


@router.post("/menu/images", response_model=schemas.ResponseModel)
def upload_menu_image(
    file: UploadFile = File(...),
    productId: int | None = Form(None),
    db: Session = Depends(get_db),
    _current_user: models.User = Depends(get_authenticated_user),
):
    image_path = save_menu_image(file)
    product = None

    if productId is not None:
        product = db.query(models.Product).filter(models.Product.id == productId).first()
        if not product:
            raise HTTPException(status_code=404, detail="菜品不存在")

        product.image = image_path
        db.commit()
        db.refresh(product)

    return schemas.ResponseModel(data={
        "image": image_path,
        "product": serialize_product(product) if product else None,
    })


@router.get("/fridge/items", response_model=schemas.ResponseModel)
def get_fridge_items(
    db: Session = Depends(get_db),
    _current_user: models.User = Depends(get_authenticated_user),
):
    items = db.query(models.FridgeItem).order_by(
        models.FridgeItem.name,
        models.FridgeItem.id,
    ).all()
    return schemas.ResponseModel(data=[serialize_fridge_item(item) for item in items])


@router.get("/fridge/recommended-products", response_model=schemas.ResponseModel)
def get_fridge_recommended_products(
    ingredientName: str | None = None,
    db: Session = Depends(get_db),
    _current_user: models.User = Depends(get_authenticated_user),
):
    return schemas.ResponseModel(
        data=build_fridge_product_recommendations(db, serialize_product, ingredientName)
    )


@router.post("/fridge/items", response_model=schemas.ResponseModel)
def create_fridge_item(
    req: schemas.FridgeItemCreate,
    db: Session = Depends(get_db),
    _current_user: models.User = Depends(get_authenticated_user),
):
    item = (
        db.query(models.FridgeItem)
        .filter(models.FridgeItem.name == req.name, models.FridgeItem.unit == req.unit)
        .first()
    )
    if item:
        item.quantity = req.quantity
        item.remark = (req.remark or "").strip()
    else:
        item = models.FridgeItem(
            name=req.name,
            unit=req.unit,
            quantity=req.quantity,
            remark=(req.remark or "").strip(),
        )
        db.add(item)

    db.commit()
    db.refresh(item)
    return schemas.ResponseModel(data=serialize_fridge_item(item))


@router.put("/fridge/items/{item_id}", response_model=schemas.ResponseModel)
def update_fridge_item(
    item_id: int,
    req: schemas.FridgeItemUpdate,
    db: Session = Depends(get_db),
    _current_user: models.User = Depends(get_authenticated_user),
):
    item = db.query(models.FridgeItem).filter(models.FridgeItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="食材不存在")

    duplicated = (
        db.query(models.FridgeItem)
        .filter(
            models.FridgeItem.id != item_id,
            models.FridgeItem.name == req.name,
            models.FridgeItem.unit == req.unit,
        )
        .first()
    )
    if duplicated:
        raise HTTPException(status_code=400, detail="同名同单位食材已存在")

    item.name = req.name
    item.unit = req.unit
    item.quantity = req.quantity
    item.remark = (req.remark or "").strip()
    db.commit()
    db.refresh(item)
    return schemas.ResponseModel(data=serialize_fridge_item(item))


@router.delete("/fridge/items/{item_id}", response_model=schemas.ResponseModel)
def delete_fridge_item(
    item_id: int,
    db: Session = Depends(get_db),
    _current_user: models.User = Depends(get_authenticated_user),
):
    item = db.query(models.FridgeItem).filter(models.FridgeItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="食材不存在")

    db.delete(item)
    db.commit()
    return schemas.ResponseModel(data={"deleted": True})


@router.post("/menu/categories", response_model=schemas.ResponseModel)
def create_or_update_category(
    req: schemas.AdminCategoryCreate,
    db: Session = Depends(get_db),
    _current_user: models.User = Depends(get_authenticated_user),
):
    category = db.query(models.Category).filter(models.Category.id == req.id).first()
    if category:
        category.name = req.name
        if req.sortOrder is not None:
            category.sort_order = req.sortOrder
    else:
        next_sort = (db.query(func.max(models.Category.sort_order)).scalar() or 0) + 1
        category = models.Category(
            id=req.id,
            name=req.name,
            sort_order=req.sortOrder if req.sortOrder is not None else next_sort,
        )
        db.add(category)

    db.commit()
    db.refresh(category)
    return schemas.ResponseModel(data={
        "id": category.id,
        "name": category.name,
        "sortOrder": category.sort_order,
    })


@router.post("/menu/products", response_model=schemas.ResponseModel)
def create_product(
    name: str = Form(...),
    categoryId: str = Form(...),
    categoryName: str | None = Form(None),
    price: float = Form(0),
    description: str = Form(""),
    monthlySales: str = Form(""),
    image: str | None = Form(None),
    file: UploadFile | None = File(None),
    db: Session = Depends(get_db),
    _current_user: models.User = Depends(get_authenticated_user),
):
    product_name = name.strip()
    if not product_name:
        raise HTTPException(status_code=400, detail="菜品名称不能为空")

    category = get_or_create_category(db, categoryId, categoryName)
    image_path = save_menu_image(file) if file else (image or get_default_image(category.id))

    product = models.Product(
        category_id=category.id,
        name=product_name,
        description=description,
        image=image_path,
        monthly_sales=monthlySales,
    )
    db.add(product)
    db.flush()
    db.add(models.ProductSpec(product_id=product.id, name="常规", price=price))
    db.commit()
    db.refresh(product)

    return schemas.ResponseModel(data=serialize_product(product))


@router.get("/menu/products/{product_id}/ingredients", response_model=schemas.ResponseModel)
def get_product_ingredients(
    product_id: int,
    db: Session = Depends(get_db),
    _current_user: models.User = Depends(get_authenticated_user),
):
    product = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="菜品不存在")

    ingredients = db.query(models.ProductIngredient).filter(
        models.ProductIngredient.product_id == product_id
    ).order_by(models.ProductIngredient.id).all()
    return schemas.ResponseModel(
        data=[serialize_product_ingredient(ingredient) for ingredient in ingredients]
    )


@router.put("/menu/products/{product_id}/ingredients", response_model=schemas.ResponseModel)
def update_product_ingredients(
    product_id: int,
    req: schemas.ProductIngredientsUpdate,
    db: Session = Depends(get_db),
    _current_user: models.User = Depends(get_authenticated_user),
):
    product = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="菜品不存在")

    merged = {}
    for ingredient in req.ingredients:
        key = (ingredient.name, ingredient.unit)
        merged[key] = merged.get(key, 0) + ingredient.quantity

    db.query(models.ProductIngredient).filter(
        models.ProductIngredient.product_id == product_id
    ).delete(synchronize_session=False)
    db.flush()

    for (name, unit), quantity in merged.items():
        db.add(models.ProductIngredient(
            product_id=product_id,
            name=name,
            unit=unit,
            quantity=quantity,
        ))

    db.commit()
    db.refresh(product)
    ingredients = db.query(models.ProductIngredient).filter(
        models.ProductIngredient.product_id == product_id
    ).order_by(models.ProductIngredient.id).all()
    return schemas.ResponseModel(
        data=[serialize_product_ingredient(ingredient) for ingredient in ingredients]
    )


@router.get("/orders", response_model=schemas.ResponseModel)
def get_all_orders(
    status: str | None = None,
    page: int = 1,
    size: int = 20,
    db: Session = Depends(get_db),
    _current_user: models.User = Depends(get_admin_user),
):
    page = max(page, 1)
    size = min(max(size, 1), 100)
    query = db.query(models.Order, models.User).join(
        models.User, models.User.id == models.Order.user_id
    )
    if status:
        query = query.filter(models.Order.status == status)

    rows = (
        query.order_by(models.Order.created_at.desc())
        .offset((page - 1) * size)
        .limit(size)
        .all()
    )
    return schemas.ResponseModel(
        data=[build_admin_order_schema(order, user, db) for order, user in rows]
    )


@router.get("/orders/detail", response_model=schemas.ResponseModel)
def get_admin_order_detail(
    orderNo: str,
    db: Session = Depends(get_db),
    _current_user: models.User = Depends(get_admin_user),
):
    row = (
        db.query(models.Order, models.User)
        .join(models.User, models.User.id == models.Order.user_id)
        .filter(models.Order.order_no == orderNo)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="订单不存在")

    order, user = row
    return schemas.ResponseModel(data=build_admin_order_schema(order, user, db))


@router.post("/orders/{order_no}/confirm", response_model=schemas.ResponseModel)
def confirm_order_requirement(
    order_no: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    _current_user: models.User = Depends(get_admin_user),
):
    row = (
        db.query(models.Order, models.User)
        .join(models.User, models.User.id == models.Order.user_id)
        .filter(models.Order.order_no == order_no)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="订单不存在")

    order, user = row
    should_notify = not bool(order.merchant_confirmed_at)
    if should_notify:
        order.merchant_confirmed_at = datetime.now()
        db.commit()
        db.refresh(order)

        subscription_id = reserve_order_confirmation_subscription(db, order.id)
        if subscription_id:
            background_tasks.add_task(deliver_order_confirmation_subscription, subscription_id)

    return schemas.ResponseModel(data=build_admin_order_schema(order, user, db))


@router.get("/notifications/config", response_model=schemas.ResponseModel)
def get_notification_config(
    db: Session = Depends(get_db),
    _current_user: models.User = Depends(get_admin_user),
):
    available_count = (
        db.query(models.NotificationSubscription)
        .filter(
            models.NotificationSubscription.admin_user_id == settings.ADMIN_USER_ID,
            models.NotificationSubscription.status == "available",
        )
        .count()
    )
    return schemas.ResponseModel(data={
        "configured": is_order_notification_configured(),
        "templateId": settings.WECHAT_ORDER_TEMPLATE_ID if is_order_notification_configured() else "",
        "availableCount": available_count,
    })


@router.post("/notifications/subscriptions", response_model=schemas.ResponseModel)
def create_notification_subscription(
    req: schemas.NotificationSubscriptionCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_admin_user),
):
    if not is_order_notification_configured():
        raise HTTPException(status_code=400, detail="订阅消息模板未配置")
    if not req.accepted:
        raise HTTPException(status_code=400, detail="管理员未授权订阅消息")

    subscription = models.NotificationSubscription(
        admin_user_id=current_user.id,
        status="available",
    )
    db.add(subscription)
    db.commit()
    db.refresh(subscription)
    return schemas.ResponseModel(data={
        "subscriptionId": subscription.id,
        "status": subscription.status,
    })
