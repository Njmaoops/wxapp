import pymysql
from app.config import settings
from app.database import engine, Base
from app import models
from sqlalchemy.orm import Session
from seed_data import CATEGORIES, MENU_ITEMS

def init():
    # 1. 确保数据库存在
    print("Checking database...")
    db_url = settings.DATABASE_URL
    # 解析出没有 db name 的 url，以用来建库
    # mysql+pymysql://root:123456@127.0.0.1:3306/order_app_db?charset=utf8mb4
    import urllib.parse
    parsed = urllib.parse.urlparse(db_url)
    db_name = parsed.path.lstrip('/')
    base_url = f"{parsed.scheme}://{parsed.netloc}/"
    
    conn = pymysql.connect(host=parsed.hostname, port=parsed.port or 3306, user=parsed.username, password=parsed.password)
    try:
        with conn.cursor() as cursor:
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {db_name} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
        conn.commit()
    finally:
        conn.close()

    print(f"Database {db_name} is ready.")

    # 2. 创建所有表
    print("Creating tables...")
    Base.metadata.create_all(bind=engine)
    print("Tables created.")

    # 3. 插入测试数据
    with Session(engine) as session:
        # 检查是否已有店铺
        store = session.query(models.Store).first()
        if not store:
            print("Inserting dummy data...")
            store = models.Store(name="xxx私房菜", is_open=True, notice="欢迎光临！")
            session.add(store)

            # 分类
            for item in CATEGORIES:
                session.add(models.Category(**item))
            session.commit() # commit categories first to get references

            # 菜品
            for item in MENU_ITEMS:
                product = models.Product(
                    id=item["id"],
                    category_id=item["categoryId"],
                    name=item["name"],
                    description=item.get("description", ""),
                    image=item.get("image", ""),
                    monthly_sales=item.get("monthlySales", "")
                )
                session.add(product)
                session.flush()

                for spec in item.get("specs", []):
                    session.add(models.ProductSpec(
                        product_id=product.id,
                        name=spec["name"],
                        price=spec["price"]
                    ))

            session.commit()
            print("Dummy data inserted successfully.")
        else:
            print("Data already exists. Skipping data insertion.")

if __name__ == "__main__":
    init()
