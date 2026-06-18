import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from jose import jwt

from .. import schemas, models
from ..dependencies import get_db
from ..config import settings

router = APIRouter(prefix="/user", tags=["User"])


def exchange_code_for_session(code: str):
    app_id = (settings.WECHAT_APP_ID or "").strip()
    app_secret = (settings.WECHAT_APP_SECRET or "").strip()
    if not app_id or not app_secret:
        raise HTTPException(status_code=500, detail="未配置微信小程序 AppID/AppSecret")

    params = urlencode({
        "appid": app_id,
        "secret": app_secret,
        "js_code": code,
        "grant_type": "authorization_code"
    })
    url = f"https://api.weixin.qq.com/sns/jscode2session?{params}"

    try:
        with urlopen(url, timeout=8) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=502, detail="调用微信登录服务失败") from exc

    if payload.get("errcode"):
        raise HTTPException(
            status_code=400,
            detail=f"微信登录失败: {payload.get('errcode')} {payload.get('errmsg', '')}".strip()
        )

    openid = payload.get("openid")
    if not openid:
        raise HTTPException(status_code=400, detail="微信登录失败：未获取到 openid")

    return payload

def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def build_login_data(user: models.User):
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": str(user.id)}, expires_delta=access_token_expires
    )

    return schemas.LoginData(
        token=access_token,
        userInfo=schemas.UserInfo(
            userId=user.id,
            openid=user.openid,
            nickname=user.nickname
        )
    )


def get_or_create_mock_user(db: Session):
    user = db.query(models.User).filter(
        models.User.openid == settings.MOCK_USER_OPENID
    ).first()

    if not user:
        user = models.User(
            openid=settings.MOCK_USER_OPENID,
            nickname=settings.MOCK_USER_NICKNAME
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    return user


@router.post("/mock-login", response_model=schemas.ResponseModel)
def mock_login(db: Session = Depends(get_db)):
    """开发用模拟登录：始终返回同一个固定账号。"""
    user = get_or_create_mock_user(db)
    return schemas.ResponseModel(data=build_login_data(user))


@router.post("/wx-login", response_model=schemas.ResponseModel)
def wx_login(req: schemas.WxLoginRequest, db: Session = Depends(get_db)):
    """兼容旧客户端；当前同样只返回固定模拟账号。"""
    _ = req
    user = get_or_create_mock_user(db)
    return schemas.ResponseModel(data=build_login_data(user))
