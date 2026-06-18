from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # MySQL 连接配置，默认按照您的要求：root:123456@localhost
    DATABASE_URL: str = "mysql+pymysql://root:123456@127.0.0.1:3306/order_app_db?charset=utf8mb4"
    SECRET_KEY: str = "09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7 # 7 days
    WECHAT_APP_ID: str = "wx6eae561c1e910497"
    WECHAT_APP_SECRET: str = "8ff4800e78f81ff3d0ffb4e865db2846"
    MOCK_USER_OPENID: str = "mock_user_001"
    MOCK_USER_NICKNAME: str = "模拟用户"

settings = Settings()
