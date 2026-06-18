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

@router.post("/wx-login", response_model=schemas.ResponseModel)
def wx_login(req: schemas.WxLoginRequest, db: Session = Depends(get_db)):
    session_data = exchange_code_for_session(req.code)
    openid = session_data["openid"]
    nickname = (req.nickname or "").strip() or "微信用户"

    user = db.query(models.User).filter(models.User.openid == openid).first()
    if not user:
        user = models.User(openid=openid, nickname=nickname)
        db.add(user)
        db.commit()
        db.refresh(user)
    elif nickname and user.nickname != nickname:
        user.nickname = nickname
        db.commit()
        db.refresh(user)

    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": str(user.id)}, expires_delta=access_token_expires
    )

    return schemas.ResponseModel(
        data=schemas.LoginData(
            token=access_token,
            userInfo=schemas.UserInfo(
                userId=user.id,
                openid=user.openid,
                nickname=user.nickname
            )
        )
    )
