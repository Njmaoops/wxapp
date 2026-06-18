from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from .. import schemas, models
from ..dependencies import get_db

router = APIRouter(prefix="/store", tags=["Store"])

@router.get("/info", response_model=schemas.ResponseModel)
def get_store_info(db: Session = Depends(get_db)):
    store = db.query(models.Store).first()
    if not store:
        return schemas.ResponseModel(code=404, msg="店铺信息未找到")
    
    return schemas.ResponseModel(
        data=schemas.StoreInfo(
            storeId=store.id,
            storeName=store.name,
            isOpen=store.is_open,
            notice=store.notice or "欢迎光临！"
        )
    )
