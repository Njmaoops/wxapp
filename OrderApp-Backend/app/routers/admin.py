from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import models, schemas
from ..config import settings
from ..dependencies import get_admin_user, get_authenticated_user, get_db
from ..routers.order import build_order_schema
from ..wechat import is_order_notification_configured

router = APIRouter(prefix="/admin", tags=["Admin"])

MENU_IMAGE_DIR = Path(__file__).resolve().parents[2] / "static" / "images" / "menu"
UPLOAD_DIR = MENU_IMAGE_DIR / "uploads"
DEFAULT_MENU_IMAGE = "/images/menu/dog-placeholder.png"
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}


def build_admin_order_schema(order: models.Order, user: models.User):
    order_data = build_order_schema(order).model_dump()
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
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_IMAGE_EXTENSIONS:
        raise HTTPException(status_code=400, detail="只支持 jpg、jpeg、png、webp、gif 图片")

    content_type = (file.content_type or "").lower()
    if not content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="上传文件必须是图片")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid4().hex}{suffix}"
    target = UPLOAD_DIR / filename

    with target.open("wb") as out:
        while chunk := file.file.read(1024 * 1024):
            out.write(chunk)

    return f"/images/menu/uploads/{filename}"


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
        data=[build_admin_order_schema(order, user) for order, user in rows]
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
    return schemas.ResponseModel(data=build_admin_order_schema(order, user))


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
