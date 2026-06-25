from sqlalchemy import Boolean, Column, Integer, String, Float, ForeignKey, Text, DateTime, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .database import Base

class Store(Base):
    __tablename__ = "stores"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), nullable=False)
    is_open = Column(Boolean, default=True)
    notice = Column(String(200))

class Category(Base):
    __tablename__ = "categories"
    id = Column(String(50), primary_key=True, index=True)
    name = Column(String(50), nullable=False)
    sort_order = Column(Integer, default=0)

    products = relationship("Product", back_populates="category")

class Product(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True, index=True)
    category_id = Column(String(50), ForeignKey("categories.id"))
    name = Column(String(100), nullable=False)
    description = Column(String(200))
    image = Column(String(200))
    monthly_sales = Column(String(50))

    category = relationship("Category", back_populates="products")
    specs = relationship("ProductSpec", back_populates="product", cascade="all, delete-orphan")
    property_groups = relationship("PropertyGroup", back_populates="product", cascade="all, delete-orphan")
    ingredients = relationship("ProductIngredient", back_populates="product", cascade="all, delete-orphan")

class ProductSpec(Base):
    __tablename__ = "product_specs"
    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"))
    name = Column(String(50), nullable=False)
    price = Column(Float, nullable=False)

    product = relationship("Product", back_populates="specs")

class PropertyGroup(Base):
    __tablename__ = "property_groups"
    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"))
    name = Column(String(50), nullable=False)

    product = relationship("Product", back_populates="property_groups")
    options = relationship("PropertyOption", back_populates="group", cascade="all, delete-orphan")

class PropertyOption(Base):
    __tablename__ = "property_options"
    id = Column(Integer, primary_key=True, index=True)
    group_id = Column(Integer, ForeignKey("property_groups.id"))
    name = Column(String(50), nullable=False)
    price = Column(Float, default=0.0)

    group = relationship("PropertyGroup", back_populates="options")


class FridgeItem(Base):
    __tablename__ = "fridge_items"
    __table_args__ = (
        UniqueConstraint("name", "unit", name="uq_fridge_item_name_unit"),
    )

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, index=True)
    unit = Column(String(10), nullable=False)
    quantity = Column(Integer, nullable=False, default=0)
    remark = Column(String(200), default="")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class ProductIngredient(Base):
    __tablename__ = "product_ingredients"
    __table_args__ = (
        UniqueConstraint("product_id", "name", "unit", name="uq_product_ingredient_name_unit"),
    )

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False, index=True)
    name = Column(String(100), nullable=False)
    unit = Column(String(10), nullable=False)
    quantity = Column(Integer, nullable=False, default=1)

    product = relationship("Product", back_populates="ingredients")

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    openid = Column(String(100), unique=True, index=True)
    nickname = Column(String(50))
    avatar = Column(String(200))
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Order(Base):
    __tablename__ = "orders"
    id = Column(Integer, primary_key=True, index=True)
    order_no = Column(String(50), unique=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    total_amount = Column(Float, nullable=False)
    remark = Column(String(200))
    status = Column(String(20), default="pending_payment") # pending_payment, completed, etc.
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    merchant_confirmed_at = Column(DateTime(timezone=True))

    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")

class OrderItem(Base):
    __tablename__ = "order_items"
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"))
    product_id = Column(Integer)
    product_name = Column(String(100))
    spec_name = Column(String(50))
    properties = Column(Text) # Store as JSON string
    price = Column(Float)
    quantity = Column(Integer)

    order = relationship("Order", back_populates="items")


class NotificationSubscription(Base):
    __tablename__ = "notification_subscriptions"

    id = Column(Integer, primary_key=True, index=True)
    admin_user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    status = Column(String(20), nullable=False, default="available", index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=True, index=True)
    failure_reason = Column(String(500))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    sent_at = Column(DateTime(timezone=True))


class OrderConfirmationSubscription(Base):
    __tablename__ = "order_confirmation_subscriptions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False, index=True)
    status = Column(String(20), nullable=False, default="available", index=True)
    failure_reason = Column(String(500))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    sent_at = Column(DateTime(timezone=True))
