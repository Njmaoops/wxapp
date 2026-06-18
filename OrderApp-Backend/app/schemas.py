from pydantic import BaseModel
from typing import List, Optional, Any

# ============ Response Wrapper ============
class ResponseModel(BaseModel):
    code: int = 200
    msg: str = "success"
    data: Optional[Any] = None

# ============ User & Auth ============
class WxLoginRequest(BaseModel):
    code: str
    nickname: Optional[str] = None

class UserInfo(BaseModel):
    userId: int
    openid: str
    nickname: str

class LoginData(BaseModel):
    token: str
    userInfo: UserInfo

# ============ Store ============
class StoreInfo(BaseModel):
    storeId: int
    storeName: str
    isOpen: bool
    notice: str

# ============ Menu ============
class CategorySchema(BaseModel):
    id: str
    name: str

    class Config:
        orm_mode = True

class SpecSchema(BaseModel):
    name: str
    price: float

    class Config:
        orm_mode = True

class PropertyOptionSchema(BaseModel):
    name: str
    price: float

    class Config:
        orm_mode = True

class PropertyGroupSchema(BaseModel):
    name: str
    options: List[PropertyOptionSchema]

    class Config:
        orm_mode = True

class ProductSchema(BaseModel):
    id: int
    categoryId: str
    name: str
    description: Optional[str] = None
    image: Optional[str] = None
    monthlySales: Optional[str] = None
    specs: List[SpecSchema] = []
    propertyGroups: List[PropertyGroupSchema] = []

    class Config:
        orm_mode = True

class MenuData(BaseModel):
    categories: List[CategorySchema]
    products: List[ProductSchema]

class AdminCategoryCreate(BaseModel):
    id: str
    name: str
    sortOrder: Optional[int] = None

# ============ Order ============
class OrderItemSubmit(BaseModel):
    productId: int
    productName: str
    specName: str
    properties: List[str]
    price: float
    quantity: int

class OrderSubmitRequest(BaseModel):
    totalAmount: float
    remark: Optional[str] = ""
    items: List[OrderItemSubmit]

class PayParams(BaseModel):
    timeStamp: str
    nonceStr: str
    package: str
    signType: str
    paySign: str

class OrderSubmitData(BaseModel):
    orderId: str
    status: str
    payParams: PayParams

class OrderItemSchema(BaseModel):
    productId: int
    productName: str
    specName: str
    properties: List[str]
    price: float
    quantity: int

class OrderListSchema(BaseModel):
    orderId: int
    orderNo: str
    totalAmount: float
    status: str
    createdAt: str
    remark: str
    items: List[OrderItemSchema]

class OrderDetailSchema(OrderListSchema):
    pass
