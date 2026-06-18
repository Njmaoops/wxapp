from collections import Counter

from app import models
from app.database import SessionLocal
from seed_data import CATEGORIES, DISH_DEFINITIONS

OLD_CATEGORY_IDS = ("recommend", "veggie")
EXPECTED_COUNTS = {
    "pork_stir_fry": 11,
    "pork_main": 11,
    "chicken": 6,
    "beef_lamb": 6,
    "seafood": 6,
    "egg_tofu": 9,
    "leafy_veggie": 9,
    "root_veggie": 7,
}


def validate_definitions():
    ids = [product_id for product_id, _, _ in DISH_DEFINITIONS]
    names = [name for _, name, _ in DISH_DEFINITIONS]
    counts = Counter(category_id for _, _, category_id in DISH_DEFINITIONS)

    if len(ids) != 65 or len(set(ids)) != 65 or sorted(ids) != list(range(1, 66)):
        raise ValueError("菜品定义必须包含不重复且连续的 ID 1-65")
    if len(set(names)) != 65:
        raise ValueError("菜品名称存在重复")
    if dict(counts) != EXPECTED_COUNTS:
        raise ValueError(f"分类数量不符合预期: {dict(counts)}")


def migrate_menu_categories():
    validate_definitions()
    db = SessionLocal()
    try:
        for item in CATEGORIES:
            category = db.query(models.Category).filter(models.Category.id == item["id"]).first()
            if category:
                category.name = item["name"]
                category.sort_order = item["sort_order"]
            else:
                db.add(models.Category(**item))
        db.flush()

        products = {
            product.id: product
            for product in db.query(models.Product).filter(
                models.Product.id.in_([item[0] for item in DISH_DEFINITIONS])
            ).all()
        }
        missing_ids = sorted(set(range(1, 66)) - set(products))
        if missing_ids:
            raise ValueError(f"数据库缺少菜品 ID: {missing_ids}")

        for product_id, expected_name, category_id in DISH_DEFINITIONS:
            product = products[product_id]
            if product.name != expected_name:
                raise ValueError(
                    f"菜品 ID {product_id} 名称不匹配：数据库为“{product.name}”，"
                    f"预期为“{expected_name}”"
                )
            product.category_id = category_id
        db.flush()

        for old_category_id in OLD_CATEGORY_IDS:
            remaining = db.query(models.Product).filter(
                models.Product.category_id == old_category_id
            ).count()
            if remaining == 0:
                db.query(models.Category).filter(
                    models.Category.id == old_category_id
                ).delete(synchronize_session=False)

        db.commit()
        print("菜品分类迁移完成。")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    migrate_menu_categories()
