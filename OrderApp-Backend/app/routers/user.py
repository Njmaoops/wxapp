from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session
from datetime import datetime, timedelta, timezone
from jose import jwt

from .. import schemas, models
from ..dependencies import get_authenticated_user, get_db
from ..image_uploads import save_uploaded_image
from ..config import settings
from ..wechat import exchange_code_for_session

router = APIRouter(prefix="/user", tags=["User"])

AVATAR_UPLOAD_DIR = Path(__file__).resolve().parents[2] / "static" / "images" / "avatars" / "uploads"

def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def get_default_nickname(user_id: int):
    return f"微信用户#{user_id}"


def save_avatar_image(file: UploadFile):
    return save_uploaded_image(file, AVATAR_UPLOAD_DIR, "/images/avatars/uploads")


def build_user_info(user: models.User):
    return schemas.UserInfo(
        userId=user.id,
        openid=user.openid,
        nickname=user.nickname or get_default_nickname(user.id),
        avatar=user.avatar,
        isAdmin=user.id == settings.ADMIN_USER_ID,
    )


def build_login_data(user: models.User):
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": str(user.id)}, expires_delta=access_token_expires
    )

    return schemas.LoginData(
        token=access_token,
        userInfo=build_user_info(user),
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
        user.nickname = get_default_nickname(user.id)
        db.commit()
        db.refresh(user)
    elif (user.nickname or "").strip() in {"", "微信用户", f"微信用户 #{user.id}"}:
        user.nickname = get_default_nickname(user.id)
        db.commit()
        db.refresh(user)

    return schemas.ResponseModel(data=build_login_data(user))


@router.put("/nickname", response_model=schemas.ResponseModel)
def update_nickname(
    req: schemas.UserNicknameUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_authenticated_user),
):
    nickname = req.nickname.strip()
    if not nickname:
        raise HTTPException(status_code=400, detail="昵称不能为空")
    if len(nickname) > 50:
        raise HTTPException(status_code=400, detail="昵称不能超过50个字符")

    current_user.nickname = nickname
    db.commit()
    db.refresh(current_user)
    return schemas.ResponseModel(data=build_user_info(current_user))


@router.post("/avatar", response_model=schemas.ResponseModel)
def update_avatar(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_authenticated_user),
):
    current_user.avatar = save_avatar_image(file)
    db.commit()
    db.refresh(current_user)
    return schemas.ResponseModel(data=build_user_info(current_user))
