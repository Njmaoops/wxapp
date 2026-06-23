from pydantic import BaseModel, ConfigDict, Field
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
    avatar: Optional[str] = None
    isAdmin: bool = False

class UserNicknameUpdate(BaseModel):
    nickname: str = Field(min_length=1, max_length=50)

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
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str

class SpecSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    price: float

class PropertyOptionSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    price: float

class PropertyGroupSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    options: List[PropertyOptionSchema]

class ProductSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    categoryId: str
    name: str
    description: Optional[str] = None
    image: Optional[str] = None
    monthlySales: Optional[str] = None
    specs: List[SpecSchema] = []
    propertyGroups: List[PropertyGroupSchema] = []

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
    orderNo: str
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


class AdminOrderSchema(OrderDetailSchema):
    userId: int
    userNickname: str


class NotificationSubscriptionCreate(BaseModel):
    accepted: bool
