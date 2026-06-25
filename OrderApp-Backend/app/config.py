from pathlib import Path
from secrets import token_urlsafe

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[1] / ".env",
        extra="ignore",
    )

    # MySQL 连接配置，默认按照您的要求：root:123456@localhost
    DATABASE_URL: str = "mysql+pymysql://root:123456@127.0.0.1:3306/order_app_db?charset=utf8mb4"
    SECRET_KEY: str = Field(default_factory=lambda: token_urlsafe(32))
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7 # 7 days
    WECHAT_APP_ID: str = ""
    WECHAT_APP_SECRET: str = ""
    ADMIN_USER_ID: int = 1
    WECHAT_ORDER_TEMPLATE_ID: str = ""
    WECHAT_ORDER_NO_FIELD: str = ""
    WECHAT_ORDER_USER_FIELD: str = ""
    WECHAT_ORDER_AMOUNT_FIELD: str = ""
    WECHAT_ORDER_INGREDIENT_FIELD: str = ""
    WECHAT_ORDER_TIME_FIELD: str = ""
    WECHAT_CONFIRM_TEMPLATE_ID: str = ""
    WECHAT_CONFIRM_ORDER_NO_FIELD: str = ""
    WECHAT_CONFIRM_STATUS_FIELD: str = ""
    WECHAT_CONFIRM_TIME_FIELD: str = ""
    WECHAT_MINIPROGRAM_STATE: str = "developer"

settings = Settings()
