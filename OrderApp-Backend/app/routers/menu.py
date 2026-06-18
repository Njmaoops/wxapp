from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from .. import schemas, models
from ..dependencies import get_db

router = APIRouter(tags=["Menu"])

@router.get("/menu/list", response_model=schemas.ResponseModel)
def get_menu_list(db: Session = Depends(get_db)):
    categories = db.query(models.Category).order_by(
        models.Category.sort_order,
        models.Category.id,
    ).all()
    products = db.query(models.Product).order_by(models.Product.id).all()

    # 手动序列化以符合前端结构
    categories_out = [{"id": c.id, "name": c.name} for c in categories]
    products_out = []
    
    for p in products:
        specs = [{"name": s.name, "price": s.price} for s in p.specs]
        prop_groups = []
        for pg in p.property_groups:
            options = [{"name": o.name, "price": o.price} for o in pg.options]
            prop_groups.append({"name": pg.name, "options": options})
        
        products_out.append({
            "id": p.id,
            "categoryId": p.category_id,
            "name": p.name,
            "description": p.description,
            "image": p.image,
            "monthlySales": p.monthly_sales,
            "specs": specs,
            "propertyGroups": prop_groups
        })

    return schemas.ResponseModel(
        data={
            "categories": categories_out,
            "products": products_out
        }
    )

@router.get("/product/search", response_model=schemas.ResponseModel)
def search_product(keyword: str, db: Session = Depends(get_db)):
    products = db.query(models.Product).filter(
        models.Product.name.like(f"%{keyword}%")
    ).order_by(models.Product.id).all()
    
    products_out = []
    for p in products:
        specs = [{"name": s.name, "price": s.price} for s in p.specs]
        prop_groups = []
        for pg in p.property_groups:
            options = [{"name": o.name, "price": o.price} for o in pg.options]
            prop_groups.append({"name": pg.name, "options": options})
        
        products_out.append({
            "id": p.id,
            "categoryId": p.category_id,
            "name": p.name,
            "description": p.description,
            "image": p.image,
            "monthlySales": p.monthly_sales,
            "specs": specs,
            "propertyGroups": prop_groups
        })

    return schemas.ResponseModel(data=products_out)
