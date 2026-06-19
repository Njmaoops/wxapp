from sqlalchemy import text

from app import models
from app.database import Base, SessionLocal, engine


MOCK_OPENID = "mock_user_001"


def cleanup_mock_auth_data():
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        users = db.query(models.User).order_by(models.User.id).all()
        non_mock_users = [user for user in users if user.openid != MOCK_OPENID]
        if non_mock_users:
            raise RuntimeError("检测到真实用户，已停止清理，避免误删数据")

        mock_user = next((user for user in users if user.openid == MOCK_OPENID), None)
        if mock_user:
            order_ids = [
                order_id
                for (order_id,) in db.query(models.Order.id)
                .filter(models.Order.user_id == mock_user.id)
                .all()
            ]

            if order_ids:
                db.query(models.NotificationSubscription).filter(
                    models.NotificationSubscription.order_id.in_(order_ids)
                ).delete(synchronize_session=False)
                db.query(models.OrderItem).filter(
                    models.OrderItem.order_id.in_(order_ids)
                ).delete(synchronize_session=False)
                db.query(models.Order).filter(
                    models.Order.id.in_(order_ids)
                ).delete(synchronize_session=False)

            db.query(models.NotificationSubscription).filter(
                models.NotificationSubscription.admin_user_id == mock_user.id
            ).delete(synchronize_session=False)
            db.delete(mock_user)

        db.commit()
        db.execute(text("ALTER TABLE users AUTO_INCREMENT = 1"))
        db.commit()

        print("模拟登录用户及其订单数据已清理，users 自增编号已重置为 1。")


if __name__ == "__main__":
    cleanup_mock_auth_data()
