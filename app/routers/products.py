from fastapi import APIRouter, HTTPException
from typing import List
from .. import crud, schemas

router = APIRouter(prefix="/products", tags=["products"])

@router.get("/", response_model=List[schemas.ProductOut])
async def list_products():
    return await crud.get_products()

@router.get("/{product_id}", response_model=schemas.ProductOut)
async def get_product(product_id: int):
    product = await crud.get_product(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product

@router.post("/", response_model=schemas.ProductOut)
async def create_product(product: schemas.ProductCreate):
    return await crud.create_product(product)

@router.delete("/{product_id}")
async def delete_product(product_id: int):
    deleted = await crud.delete_product(product_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Product not found")
    return {"detail": "Product deleted successfully"}

@router.put("/{product_id}", response_model=schemas.ProductOut)
async def update_product(product_id: int, product: schemas.ProductCreate):
    updated = await crud.update_product(product_id, product)
    if not updated:
        raise HTTPException(status_code=404, detail="Product not found")
    return updated