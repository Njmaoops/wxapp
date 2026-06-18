from app.database import SessionLocal
from app import models

MENU_PLACEHOLDER_IMAGE = "/images/menu/dog-placeholder.png"

CATEGORIES = [
    {"id": "pork_stir_fry", "name": "🐷猪肉小炒", "sort_order": 1},
    {"id": "pork_main", "name": "🍖猪肉硬菜", "sort_order": 2},
    {"id": "chicken", "name": "🐔鸡肉料理", "sort_order": 3},
    {"id": "beef_lamb", "name": "🐮牛羊肉类", "sort_order": 4},
    {"id": "seafood", "name": "🦐海鲜水产", "sort_order": 5},
    {"id": "egg_tofu", "name": "🥚蛋类豆制品", "sort_order": 6},
    {"id": "leafy_veggie", "name": "🥬绿叶时蔬", "sort_order": 7},
    {"id": "root_veggie", "name": "🥔根茎杂蔬", "sort_order": 8},
]

# 菜品 ID 是订单兼容性的一部分，必须显式保留，不能再根据数组位置生成。
DISH_DEFINITIONS = [
    (1, "青椒肉丝", "pork_stir_fry"),
    (2, "辣椒炒肉", "pork_stir_fry"),
    (3, "洋葱炒肉", "pork_stir_fry"),
    (4, "土豆片炒肉", "pork_stir_fry"),
    (5, "宫保鸡丁", "chicken"),
    (6, "鱼香肉丝", "pork_stir_fry"),
    (7, "豆腐牛肉", "beef_lamb"),
    (8, "水煮肉片", "pork_stir_fry"),
    (9, "辣子鸡", "chicken"),
    (10, "红烧肉", "pork_main"),
    (11, "咖喱鸡", "chicken"),
    (12, "香菜牛肉", "beef_lamb"),
    (13, "菠萝牛肉", "beef_lamb"),
    (14, "蒜苔炒腊肠", "pork_stir_fry"),
    (15, "话梅排骨", "pork_main"),
    (16, "糖醋排骨", "pork_main"),
    (17, "孜然排骨", "pork_main"),
    (18, "香辣虾", "seafood"),
    (19, "香辣蟹", "seafood"),
    (20, "木须肉", "pork_stir_fry"),
    (21, "椒麻手撕鸡", "chicken"),
    (22, "蒜蓉粉丝虾", "seafood"),
    (23, "京酱肉丝", "pork_stir_fry"),
    (24, "糖醋里脊", "pork_stir_fry"),
    (25, "毛血旺", "pork_main"),
    (26, "猪肉炖粉条", "pork_main"),
    (27, "爆炒鱿鱼花", "seafood"),
    (28, "排骨年糕", "pork_main"),
    (29, "菠萝咕咾肉", "pork_main"),
    (30, "口水鸡", "chicken"),
    (31, "柠檬手撕鸡", "chicken"),
    (32, "番茄牛肉滑蛋", "beef_lamb"),
    (33, "什锦炒虾仁", "seafood"),
    (34, "番茄炖牛腩", "beef_lamb"),
    (35, "溜肉段", "pork_main"),
    (36, "锅包肉", "pork_main"),
    (37, "油焖大虾", "seafood"),
    (38, "葱爆羊肉", "beef_lamb"),
    (39, "梅菜扣肉", "pork_main"),
    (40, "青椒土豆丝", "root_veggie"),
    (41, "青椒土豆片", "root_veggie"),
    (42, "干锅花菜", "leafy_veggie"),
    (43, "蒜蓉西兰花", "leafy_veggie"),
    (44, "肉末茄子", "pork_stir_fry"),
    (45, "芹菜炒豆干", "egg_tofu"),
    (46, "番茄炒蛋", "egg_tofu"),
    (47, "黄瓜炒鸡蛋", "egg_tofu"),
    (48, "韭菜炒鸡蛋", "egg_tofu"),
    (49, "蒜蓉空心菜", "leafy_veggie"),
    (50, "蚝油生菜", "leafy_veggie"),
    (51, "蒜蓉油麦菜", "leafy_veggie"),
    (52, "日本豆腐", "egg_tofu"),
    (53, "莴笋炒鸡蛋", "egg_tofu"),
    (54, "红烧腐竹", "egg_tofu"),
    (55, "白菜油豆腐", "egg_tofu"),
    (56, "红烧冬瓜", "root_veggie"),
    (57, "酸辣卷心菜", "leafy_veggie"),
    (58, "泡椒藕片", "root_veggie"),
    (59, "糖醋藕丁", "root_veggie"),
    (60, "泡菜水晶粉", "root_veggie"),
    (61, "地三鲜", "root_veggie"),
    (62, "清炒荷兰豆", "leafy_veggie"),
    (63, "麻婆豆腐", "egg_tofu"),
    (64, "大力水手菠菜", "leafy_veggie"),
    (65, "清炒豆芽", "leafy_veggie"),
]


def build_menu_item(product_id, name, category_id):
    return {
        "id": product_id,
        "name": name,
        "description": "",
        "image": MENU_PLACEHOLDER_IMAGE,
        "tags": [],
        "monthlySales": "",
        "categoryId": category_id,
        "specs": [{"name": "常规", "price": 0}],
    }


MENU_ITEMS = [build_menu_item(*definition) for definition in DISH_DEFINITIONS]


def seed_data():
    db = SessionLocal()
    try:
        products = db.query(models.Product).all()
        for product in products:
            db.delete(product)
        db.commit()
        print("已清空原有的测试商品数据。")

        category_ids = [item["id"] for item in CATEGORIES]
        for item in CATEGORIES:
            category = db.query(models.Category).filter(models.Category.id == item["id"]).first()
            if category:
                category.name = item["name"]
                category.sort_order = item["sort_order"]
            else:
                db.add(models.Category(**item))
        db.commit()

        db.query(models.Category).filter(
            ~models.Category.id.in_(category_ids),
            ~models.Category.products.any(),
        ).delete(synchronize_session=False)

        for item in MENU_ITEMS:
            product = models.Product(
                id=item["id"],
                category_id=item["categoryId"],
                name=item["name"],
                description=item["description"],
                image=item["image"],
                monthly_sales=item["monthlySales"],
            )
            db.add(product)
            db.flush()

            for spec in item["specs"]:
                db.add(models.ProductSpec(
                    product_id=product.id,
                    name=spec["name"],
                    price=spec["price"],
                ))

        db.commit()
        print(f"成功导入 {len(MENU_ITEMS)} 条商品数据！")
    except Exception as exc:
        db.rollback()
        print(f"插入数据时发生错误: {exc}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_data()
