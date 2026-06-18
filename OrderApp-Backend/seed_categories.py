from app.database import SessionLocal
from app import models
from seed_data import CATEGORIES


def seed_categories():
    db = SessionLocal()
    try:
        category_ids = [item["id"] for item in CATEGORIES]

        # 先创建或更新目标分类，避免删除仍被菜品引用的旧分类时触发外键错误。
        for item in CATEGORIES:
            category = db.query(models.Category).filter(models.Category.id == item["id"]).first()
            if category:
                category.name = item["name"]
                category.sort_order = item["sort_order"]
            else:
                db.add(models.Category(**item))
        db.commit()

        # 这里只清理无菜品引用的旧分类；有关联菜品的分类由迁移脚本处理。
        deleted = db.query(models.Category).filter(
            ~models.Category.id.in_(category_ids),
            ~models.Category.products.any(),
        ).delete(synchronize_session=False)
        db.commit()
        print(f"成功导入/更新了 {len(CATEGORIES)} 个分类，清理 {deleted} 个空分类！")
    except Exception as exc:
        db.rollback()
        print(f"插入分类数据时发生错误: {exc}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_categories()
