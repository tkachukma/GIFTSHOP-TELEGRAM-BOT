from pydantic import BaseModel
from datetime import datetime

# ----- PRODUCT -----
class ProductBase(BaseModel):
    sku: str
    title: str
    description: str | None = None
    price_cents: int

class ProductCreate(ProductBase):
    pass

class ProductOut(ProductBase):
    id: int


# ----- CART -----
class CartItemBase(BaseModel):
    user_id: int
    product_id: int
    quantity: int

class CartItemCreate(CartItemBase):
    pass

class CartItemOut(CartItemBase):
    id: int


# ----- ORDERS -----
class OrderItemBase(BaseModel):
    product_id: int
    quantity: int
    price_cents: int

class OrderItemOut(OrderItemBase):
    id: int

class OrderBase(BaseModel):
    user_id: int
    total_price: int

class OrderOut(OrderBase):
    id: int
    created_at: datetime
    items: list[OrderItemOut] = []