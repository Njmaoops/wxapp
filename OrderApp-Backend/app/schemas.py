from pydantic import BaseModel, ConfigDict, Field, field_validator
from typing import List, Optional, Any, Literal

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


# ============ Fridge & Ingredients ============
IngredientUnit = Literal["个", "份"]


class FridgeItemBase(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    unit: IngredientUnit
    quantity: int = Field(ge=0)
    remark: Optional[str] = Field(default="", max_length=200)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str):
        value = value.strip()
        if not value:
            raise ValueError("食材名称不能为空")
        return value


class FridgeItemCreate(FridgeItemBase):
    pass


class FridgeItemUpdate(FridgeItemBase):
    pass


class FridgeItemSchema(FridgeItemBase):
    id: int
    updatedAt: str = ""


class ProductIngredientBase(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    unit: IngredientUnit
    quantity: int = Field(ge=1)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str):
        value = value.strip()
        if not value:
            raise ValueError("食材名称不能为空")
        return value


class ProductIngredientSchema(ProductIngredientBase):
    id: Optional[int] = None


class ProductIngredientsUpdate(BaseModel):
    ingredients: List[ProductIngredientBase] = []


class IngredientShortageSchema(BaseModel):
    name: str
    unit: IngredientUnit
    requiredQuantity: int
    availableQuantity: int
    shortageQuantity: int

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
    ingredientShortages: List[IngredientShortageSchema] = []
    merchantConfirmed: bool = False
    merchantConfirmedAt: str = ""

class OrderDetailSchema(OrderListSchema):
    pass


class AdminOrderSchema(OrderDetailSchema):
    userId: int
    userNickname: str


class NotificationSubscriptionCreate(BaseModel):
    accepted: bool


class OrderConfirmationSubscriptionCreate(BaseModel):
    orderNo: str
    accepted: bool
