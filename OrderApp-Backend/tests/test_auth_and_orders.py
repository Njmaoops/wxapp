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
        self.original_confirmation_sender = notifications.send_order_confirmation_notification
        self.original_order_confirmation_config = order_router.is_order_confirmation_notification_configured
        self.original_notification_confirmation_config = notifications.is_order_confirmation_notification_configured

    def tearDown(self):
        user_router.exchange_code_for_session = self.original_exchange
        notifications.SessionLocal = self.original_notification_session
        notifications.send_order_notification = self.original_notification_sender
        notifications.send_order_confirmation_notification = self.original_confirmation_sender
        order_router.is_order_confirmation_notification_configured = self.original_order_confirmation_config
        notifications.is_order_confirmation_notification_configured = self.original_notification_confirmation_config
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

    def test_fridge_items_and_product_ingredients_can_be_managed(self):
        login = self.login("fridge-user-openid")
        user = self.db.get(models.User, login.data.userInfo.userId)
        self.seed_product()

        created = admin_router.create_fridge_item(
            schemas.FridgeItemCreate(
                name="  青椒  ",
                unit="个",
                quantity=3,
                remark="冷藏",
            ),
            self.db,
            user,
        )
        self.assertEqual(created.data["name"], "青椒")
        self.assertEqual(created.data["quantity"], 3)

        listed = admin_router.get_fridge_items(self.db, user)
        self.assertEqual(len(listed.data), 1)
        self.assertEqual(listed.data[0]["unit"], "个")

        updated = admin_router.update_fridge_item(
            created.data["id"],
            schemas.FridgeItemUpdate(
                name="青椒",
                unit="个",
                quantity=5,
                remark="刚买",
            ),
            self.db,
            user,
        )
        self.assertEqual(updated.data["quantity"], 5)
        self.assertEqual(updated.data["remark"], "刚买")

        saved_ingredients = admin_router.update_product_ingredients(
            1,
            schemas.ProductIngredientsUpdate(
                ingredients=[
                    schemas.ProductIngredientBase(name="青椒", unit="个", quantity=2),
                    schemas.ProductIngredientBase(name="猪肉丝", unit="份", quantity=1),
                ]
            ),
            self.db,
            user,
        )
        self.assertEqual(len(saved_ingredients.data), 2)

        product_ingredients = admin_router.get_product_ingredients(1, self.db, user)
        self.assertEqual(
            {(item["name"], item["unit"], item["quantity"]) for item in product_ingredients.data},
            {("青椒", "个", 2), ("猪肉丝", "份", 1)},
        )

        deleted = admin_router.delete_fridge_item(created.data["id"], self.db, user)
        self.assertTrue(deleted.data["deleted"])
        self.assertEqual(admin_router.get_fridge_items(self.db, user).data, [])

    def test_fridge_recommendations_find_dishes_from_clicked_ingredient(self):
        login = self.login("recommend-user-openid")
        user = self.db.get(models.User, login.data.userInfo.userId)
        self.seed_product()
        product = self.db.get(models.Product, 1)
        product.name = "青椒肉丝"
        product_two = models.Product(id=2, category_id="test", name="青椒土豆丝")
        self.db.add(product_two)
        self.db.flush()
        self.db.add(models.ProductSpec(product_id=2, name="常规", price=10))
        self.db.add_all([
            models.ProductIngredient(product_id=1, name="青椒", unit="个", quantity=2),
            models.ProductIngredient(product_id=1, name="猪肉丝", unit="份", quantity=1),
            models.ProductIngredient(product_id=2, name="青椒", unit="个", quantity=1),
            models.ProductIngredient(product_id=2, name="土豆", unit="个", quantity=2),
            models.FridgeItem(name="青椒", unit="个", quantity=2),
            models.FridgeItem(name="猪肉丝", unit="份", quantity=1),
        ])
        self.db.commit()

        result = admin_router.get_fridge_recommended_products("青椒", self.db, user)

        self.assertEqual(
            [item["product"]["name"] for item in result.data["canCook"]],
            ["青椒肉丝"],
        )
        self.assertEqual(
            [item["product"]["name"] for item in result.data["almostCook"]],
            ["青椒土豆丝"],
        )
        self.assertEqual(
            result.data["almostCook"][0]["shortages"][0]["name"],
            "土豆",
        )

    def test_order_detail_includes_ingredient_shortages_without_consuming_fridge(self):
        admin_login = self.login("admin-openid")
        customer_login = self.login("shortage-customer-openid")
        admin_user = self.db.get(models.User, admin_login.data.userInfo.userId)
        customer_user = self.db.get(models.User, customer_login.data.userInfo.userId)
        self.seed_product()

        self.db.add_all([
            models.ProductIngredient(product_id=1, name="青椒", unit="个", quantity=2),
            models.ProductIngredient(product_id=1, name="猪肉丝", unit="份", quantity=1),
            models.FridgeItem(name="青椒", unit="个", quantity=1),
        ])
        self.db.commit()

        result = order_router.submit_order(
            schemas.OrderSubmitRequest(
                totalAmount=25,
                items=[
                    schemas.OrderItemSubmit(
                        productId=1,
                        productName="测试菜",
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

        detail = admin_router.get_admin_order_detail(
            result.data.orderNo, self.db, admin_user
        )
        shortages = {
            (item.name, item.unit): item
            for item in detail.data.ingredientShortages
        }
        self.assertEqual(shortages[("青椒", "个")].requiredQuantity, 4)
        self.assertEqual(shortages[("青椒", "个")].availableQuantity, 1)
        self.assertEqual(shortages[("青椒", "个")].shortageQuantity, 3)
        self.assertEqual(shortages[("猪肉丝", "份")].shortageQuantity, 2)

        self.db.expire_all()
        fridge_item = self.db.query(models.FridgeItem).filter(
            models.FridgeItem.name == "青椒",
            models.FridgeItem.unit == "个",
        ).first()
        self.assertEqual(fridge_item.quantity, 1)

    def test_admin_can_confirm_order_and_reserve_user_confirmation_notice(self):
        admin_login = self.login("admin-openid")
        customer_login = self.login("confirm-customer-openid")
        admin_user = self.db.get(models.User, admin_login.data.userInfo.userId)
        customer_user = self.db.get(models.User, customer_login.data.userInfo.userId)
        self.seed_product()

        result = order_router.submit_order(
            schemas.OrderSubmitRequest(
                totalAmount=12.5,
                items=[
                    schemas.OrderItemSubmit(
                        productId=1,
                        productName="测试菜",
                        specName="常规",
                        properties=[],
                        price=12.5,
                        quantity=1,
                    )
                ],
            ),
            BackgroundTasks(),
            self.db,
            customer_user.id,
        )

        order_router.is_order_confirmation_notification_configured = lambda: True
        notifications.is_order_confirmation_notification_configured = lambda: True
        subscription_result = order_router.create_order_confirmation_subscription(
            schemas.OrderConfirmationSubscriptionCreate(
                orderNo=result.data.orderNo,
                accepted=True,
            ),
            self.db,
            customer_user.id,
        )
        self.assertEqual(subscription_result.data["status"], "available")

        confirmed = admin_router.confirm_order_requirement(
            result.data.orderNo,
            BackgroundTasks(),
            self.db,
            admin_user,
        )
        self.assertTrue(confirmed.data.merchantConfirmed)
        self.assertTrue(confirmed.data.merchantConfirmedAt)

        subscription = self.db.get(
            models.OrderConfirmationSubscription,
            subscription_result.data["subscriptionId"],
        )
        self.assertEqual(subscription.status, "reserved")

        notifications.SessionLocal = self.Session
        notifications.send_order_confirmation_notification = lambda *_args: {"errcode": 0}
        notifications.deliver_order_confirmation_subscription(subscription.id)
        self.db.expire_all()
        self.assertEqual(
            self.db.get(models.OrderConfirmationSubscription, subscription.id).status,
            "sent",
        )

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
