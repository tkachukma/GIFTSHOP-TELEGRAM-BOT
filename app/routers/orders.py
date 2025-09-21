from fastapi import APIRouter, HTTPException
from typing import List
from .. import crud, schemas

router = APIRouter(prefix="/orders", tags=["orders"])

@router.post("/{user_id}", response_model=int)
async def create_order(user_id: int):
    order_id = await crud.create_order(user_id)
    if not order_id:
        raise HTTPException(status_code=400, detail="Cart is empty")
    return order_id

@router.get("/{user_id}", response_model=List[schemas.OrderOut])
async def get_orders(user_id: int):
    return await crud.get_orders(user_id)

@router.get("/details/{order_id}", response_model=schemas.OrderOut)
async def get_order(order_id: int):
    order = await crud.get_order(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order
