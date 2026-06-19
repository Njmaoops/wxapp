from datetime import datetime

from sqlalchemy.orm import Session

from . import models
from .config import settings
from .database import SessionLocal
from .wechat import is_order_notification_configured, send_order_notification


def reserve_subscription(db: Session, order_id: int):
    if not is_order_notification_configured():
        return None

    subscription = (
        db.query(models.NotificationSubscription)
        .filter(
            models.NotificationSubscription.admin_user_id == settings.ADMIN_USER_ID,
            models.NotificationSubscription.status == "available",
        )
        .order_by(models.NotificationSubscription.created_at.asc())
        .with_for_update()
        .first()
    )
    if not subscription:
        return None

    subscription.status = "reserved"
    subscription.order_id = order_id
    subscription.failure_reason = None
    db.commit()
    return subscription.id


def deliver_reserved_subscription(subscription_id: int):
    with SessionLocal() as db:
        subscription = (
            db.query(models.NotificationSubscription)
            .filter(models.NotificationSubscription.id == subscription_id)
            .first()
        )
        if not subscription or subscription.status != "reserved":
            return

        order = db.query(models.Order).filter(models.Order.id == subscription.order_id).first()
        admin = db.query(models.User).filter(models.User.id == subscription.admin_user_id).first()
        customer = db.query(models.User).filter(models.User.id == order.user_id).first() if order else None

        if not order or not admin or not customer:
            subscription.status = "failed"
            subscription.failure_reason = "订单、管理员或下单用户不存在"
            db.commit()
            return

        try:
            send_order_notification(admin.openid, order, customer)
        except Exception as exc:
            subscription.status = "failed"
            subscription.failure_reason = str(exc)[:500]
        else:
            subscription.status = "sent"
            subscription.sent_at = datetime.now()

        db.commit()
