from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os
from db import init_db, get_inventory, reserve_stock

app = FastAPI(title="Inventory Service", version="1.0.0")


class ReserveRequest(BaseModel):
    product_id: str
    quantity: int


class InventoryResponse(BaseModel):
    product_id: str
    available_stock: int
    reserved_stock: int
    total_stock: int


class ReserveResponse(BaseModel):
    product_id: str
    reserved_quantity: int
    remaining_stock: int
    success: bool


@app.on_event("startup")
async def startup():
    """Initialize database on startup"""
    init_db()


@app.get("/inventory/{product_id}", response_model=InventoryResponse)
async def get_inventory_endpoint(product_id: str):
    """Get inventory information for a product"""
    inventory = get_inventory(product_id)
    
    if not inventory:
        raise HTTPException(status_code=404, detail=f"Product {product_id} not found")
    
    return InventoryResponse(
        product_id=inventory["product_id"],
        available_stock=inventory["available_stock"],
        reserved_stock=inventory["reserved_stock"],
        total_stock=inventory["total_stock"]
    )


@app.post("/inventory/reserve", response_model=ReserveResponse)
async def reserve_stock_endpoint(request: ReserveRequest):
    """Reserve stock for a product"""
    try:
        result = reserve_stock(request.product_id, request.quantity)
        
        if not result["success"]:
            raise HTTPException(
                status_code=400,
                detail=result.get("message", "Failed to reserve stock")
            )
        
        return ReserveResponse(
            product_id=result["product_id"],
            reserved_quantity=result["reserved_quantity"],
            remaining_stock=result["remaining_stock"],
            success=True
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "inventory-service"}


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("SERVICE_PORT", 8001))
    uvicorn.run(app, host="0.0.0.0", port=port)

