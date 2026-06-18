from app import models
from app.config import settings
from app.database import Base, SessionLocal, engine


def create_mock_user():
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        user = db.query(models.User).filter(
            models.User.openid == settings.MOCK_USER_OPENID
        ).first()

        if user:
            user.nickname = settings.MOCK_USER_NICKNAME
        else:
            user = models.User(
                openid=settings.MOCK_USER_OPENID,
                nickname=settings.MOCK_USER_NICKNAME
            )
            db.add(user)

        db.commit()
        db.refresh(user)
        print(
            f"模拟用户已就绪: id={user.id}, "
            f"openid={user.openid}, nickname={user.nickname}"
        )


if __name__ == "__main__":
    create_mock_user()
