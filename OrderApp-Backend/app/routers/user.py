from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime, timedelta, timezone
from jose import jwt

from .. import schemas, models
from ..dependencies import get_db
from ..config import settings
from ..wechat import exchange_code_for_session

router = APIRouter(prefix="/user", tags=["User"])

def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=15)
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
            nickname=user.nickname,
            isAdmin=user.id == settings.ADMIN_USER_ID
        )
    )


@router.post("/wx-login", response_model=schemas.ResponseModel)
def wx_login(req: schemas.WxLoginRequest, db: Session = Depends(get_db)):
    session_data = exchange_code_for_session(req.code)
    openid = session_data["openid"]

    user = db.query(models.User).filter(models.User.openid == openid).first()
    if not user:
        user = models.User(openid=openid, nickname="微信用户")
        db.add(user)
        db.flush()
        user.nickname = f"微信用户 #{user.id}"
        db.commit()
        db.refresh(user)

    return schemas.ResponseModel(data=build_login_data(user))
