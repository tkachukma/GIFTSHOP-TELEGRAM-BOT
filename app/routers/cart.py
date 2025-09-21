from fastapi import APIRouter, HTTPException
from typing import List
from .. import crud, schemas
from app.db import database
from app.models import cart_items


router = APIRouter(prefix="/cart", tags=["cart"])

@router.post("/", response_model=schemas.CartItemOut)
async def add_item(item: schemas.CartItemCreate):
    return await crud.add_to_cart(item)

@router.get("/{user_id}", response_model=List[schemas.CartItemOut])
async def get_user_cart(user_id: int):
    return await crud.get_cart(user_id)

@router.delete("/item/{item_id}")
async def remove_item(item_id: int):
    deleted = await crud.remove_from_cart(item_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Cart item not found")
    return {"detail": "Cart item removed"}

@router.delete("/{user_id}")
async def clear_cart(user_id: int):
    query = cart_items.delete().where(cart_items.c.user_id == user_id)
    await database.execute(query)
    return {"message": "Cart cleared"}