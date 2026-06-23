import io
import tempfile
import unittest
from pathlib import Path

from fastapi import BackgroundTasks, HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import models, notifications, schemas
from app.dependencies import get_admin_user, get_authenticated_user
from app.image_uploads import MAX_IMAGE_UPLOAD_BYTES, save_uploaded_image
from app.routers import admin as admin_router
from app.routers import order as order_router
from app.routers import user as user_router


class FakeUploadFile:
    def __init__(self, filename, content_type, content):
        self.filename = filename
        self.content_type = content_type
        self.file = io.BytesIO(content)


class AuthAndOrderFlowTest(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        models.Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)
        self.db = self.Session()
        self.original_exchange = user_router.exchange_code_for_session
        self.original_notification_session = notifications.SessionLocal
        self.original_notification_sender = notifications.send_order_notification

    def tearDown(self):
        user_router.exchange_code_for_session = self.original_exchange
        notifications.SessionLocal = self.original_notification_session
        notifications.send_order_notification = self.original_notification_sender
        self.db.close()
        self.engine.dispose()

    def login(self, openid):
        user_router.exchange_code_for_session = lambda _code: {"openid": openid}
        return user_router.wx_login(schemas.WxLoginRequest(code="test-code"), self.db)

    def seed_product(self):
        category = models.Category(id="test", name="测试", sort_order=1)
        product = models.Product(id=1, category_id="test", name="测试菜")
        self.db.add(category)
        self.db.add(product)
        self.db.flush()
        self.db.add(models.ProductSpec(product_id=1, name="常规", price=12.5))
        self.db.commit()

    def test_real_login_admin_permissions_and_order_visibility(self):
        admin_login = self.login("admin-openid")
        customer_login = self.login("customer-openid")

        self.assertEqual(admin_login.data.userInfo.userId, 1)
        self.assertTrue(admin_login.data.userInfo.isAdmin)
        self.assertEqual(admin_login.data.userInfo.nickname, "微信用户#1")
        self.assertEqual(customer_login.data.userInfo.userId, 2)
        self.assertFalse(customer_login.data.userInfo.isAdmin)
        self.assertEqual(customer_login.data.userInfo.nickname, "微信用户#2")

        admin_user = self.db.get(models.User, 1)
        customer_user = self.db.get(models.User, 2)
        self.assertEqual(get_admin_user(admin_user), admin_user)
        with self.assertRaises(HTTPException) as denied:
            get_admin_user(customer_user)
        self.assertEqual(denied.exception.status_code, 403)

        self.seed_product()
        result = order_router.submit_order(
            schemas.OrderSubmitRequest(
                totalAmount=25,
                items=[
                    schemas.OrderItemSubmit(
                        productId=1,
                        productName="客户端名称不会被信任",
                        specName="常规",
                        properties=[],
                        price=12.5,
                        quantity=2,
                    )
                ],
            ),
            BackgroundTasks(),
            self.db,
            customer_user.id,
        )

        self.assertEqual(result.data.orderNo, result.data.orderId)
        admin_orders = admin_router.get_all_orders(
            status=None,
            page=1,
            size=20,
            db=self.db,
            _current_user=admin_user,
        )
        self.assertEqual(len(admin_orders.data), 1)
        self.assertEqual(admin_orders.data[0].userId, customer_user.id)
        self.assertEqual(admin_orders.data[0].userNickname, "微信用户#2")

        customer_detail = order_router.get_order_detail(
            result.data.orderNo, self.db, customer_user.id
        )
        self.assertEqual(customer_detail.data.orderNo, result.data.orderNo)
        with self.assertRaises(HTTPException) as hidden:
            order_router.get_order_detail(result.data.orderNo, self.db, admin_user.id)
        self.assertEqual(hidden.exception.status_code, 404)

        admin_detail = admin_router.get_admin_order_detail(
            result.data.orderNo, self.db, admin_user
        )
        self.assertEqual(admin_detail.data.userId, customer_user.id)

    def test_user_can_update_persistent_nickname(self):
        login = self.login("nickname-openid")
        user = self.db.get(models.User, login.data.userInfo.userId)

        result = user_router.update_nickname(
            schemas.UserNicknameUpdate(nickname="  小毛大厨  "),
            self.db,
            user,
        )

        self.assertEqual(result.data.nickname, "小毛大厨")
        self.db.expire_all()
        self.assertEqual(self.db.get(models.User, user.id).nickname, "小毛大厨")
        self.assertEqual(self.login("nickname-openid").data.userInfo.nickname, "小毛大厨")

    def test_menu_management_routes_allow_every_authenticated_user(self):
        menu_paths = {
            "/admin/menu/images",
            "/admin/menu/categories",
            "/admin/menu/products",
        }
        routes = {
            route.path: {dependency.call for dependency in route.dependant.dependencies}
            for route in admin_router.router.routes
            if route.path in menu_paths
        }

        self.assertEqual(set(routes), menu_paths)
        for dependencies in routes.values():
            self.assertIn(get_authenticated_user, dependencies)
            self.assertNotIn(get_admin_user, dependencies)

    def test_image_upload_rejects_files_over_size_limit(self):
        file = FakeUploadFile(
            "too-large.jpg",
            "image/jpeg",
            b"x" * (MAX_IMAGE_UPLOAD_BYTES + 1),
        )

        with tempfile.TemporaryDirectory() as upload_dir:
            upload_path = Path(upload_dir)
            with self.assertRaises(HTTPException) as oversized:
                save_uploaded_image(file, upload_path, "/images/test")

            self.assertEqual(oversized.exception.status_code, 400)
            self.assertIn("图片不能超过", oversized.exception.detail)
            self.assertEqual(list(upload_path.iterdir()), [])

    def test_notification_delivery_marks_sent_and_failed_without_touching_order(self):
        admin = models.User(id=1, openid="admin-openid", nickname="微信用户 #1")
        customer = models.User(id=2, openid="customer-openid", nickname="微信用户 #2")
        order = models.Order(
            order_no="ORD-NOTIFICATION-TEST",
            user_id=2,
            total_amount=18,
            status="completed",
        )
        self.db.add_all([admin, customer, order])
        self.db.flush()
        subscription = models.NotificationSubscription(
            admin_user_id=1,
            order_id=order.id,
            status="reserved",
        )
        self.db.add(subscription)
        self.db.commit()

        notifications.SessionLocal = self.Session
        notifications.send_order_notification = lambda *_args: {"errcode": 0}
        notifications.deliver_reserved_subscription(subscription.id)
        self.db.expire_all()
        self.assertEqual(
            self.db.get(models.NotificationSubscription, subscription.id).status,
            "sent",
        )
        self.assertIsNotNone(
            self.db.query(models.Order).filter(models.Order.id == order.id).first()
        )

        failed_subscription = models.NotificationSubscription(
            admin_user_id=1,
            order_id=order.id,
            status="reserved",
        )
        self.db.add(failed_subscription)
        self.db.commit()

        def fail_send(*_args):
            raise RuntimeError("微信接口暂不可用")

        notifications.send_order_notification = fail_send
        notifications.deliver_reserved_subscription(failed_subscription.id)
        self.db.expire_all()
        failed = self.db.get(models.NotificationSubscription, failed_subscription.id)
        self.assertEqual(failed.status, "failed")
        self.assertIn("微信接口暂不可用", failed.failure_reason)


if __name__ == "__main__":
    unittest.main()
