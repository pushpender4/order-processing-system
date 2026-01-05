from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import httpx
import os
from db import init_db, create_order, get_order

app = FastAPI(title="Order Service", version="1.0.0")

INVENTORY_SERVICE_URL = os.getenv("INVENTORY_SERVICE_URL", "http://inventory-service:8001")
NOTIFICATION_SERVICE_URL = os.getenv("NOTIFICATION_SERVICE_URL", "http://notification-service:8002")


class OrderRequest(BaseModel):
    product_id: str
    quantity: int
    customer_email: str


class OrderResponse(BaseModel):
    order_id: str
    product_id: str
    quantity: int
    customer_email: str
    status: str


@app.on_event("startup")
async def startup():
    """Initialize database on startup"""
    init_db()


@app.post("/orders", response_model=OrderResponse)
async def create_order_endpoint(order: OrderRequest):
    """
    Create a new order.
    - Checks inventory availability
    - Reserves stock
    - Creates order in database
    - Sends notification
    """
    try:
        # Step 1: Check inventory availability
        async with httpx.AsyncClient() as client:
            inventory_response = await client.get(
                f"{INVENTORY_SERVICE_URL}/inventory/{order.product_id}"
            )
            
            if inventory_response.status_code != 200:
                raise HTTPException(
                    status_code=404,
                    detail=f"Product {order.product_id} not found in inventory"
                )
            
            inventory_data = inventory_response.json()
            available_stock = inventory_data.get("available_stock", 0)
            
            if available_stock < order.quantity:
                raise HTTPException(
                    status_code=400,
                    detail=f"Insufficient stock. Available: {available_stock}, Requested: {order.quantity}"
                )
            
            # Step 2: Reserve stock
            reserve_response = await client.post(
                f"{INVENTORY_SERVICE_URL}/inventory/reserve",
                json={
                    "product_id": order.product_id,
                    "quantity": order.quantity
                }
            )
            
            if reserve_response.status_code != 200:
                raise HTTPException(
                    status_code=500,
                    detail="Failed to reserve stock"
                )
            
            # Step 3: Create order in database
            order_id = create_order(
                product_id=order.product_id,
                quantity=order.quantity,
                customer_email=order.customer_email
            )
            
            # Step 4: Send notification (fire and forget)
            try:
                await client.post(
                    f"{NOTIFICATION_SERVICE_URL}/notify",
                    json={
                        "message": f"Order {order_id} created successfully for product {order.product_id}",
                        "recipient": order.customer_email,
                        "order_id": order_id
                    },
                    timeout=2.0
                )
            except Exception as e:
                # Log but don't fail the order if notification fails
                print(f"Notification failed: {e}")
            
            return OrderResponse(
                order_id=order_id,
                product_id=order.product_id,
                quantity=order.quantity,
                customer_email=order.customer_email,
                status="created"
            )
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@app.get("/orders/{order_id}", response_model=OrderResponse)
async def get_order_endpoint(order_id: str):
    """Get order by ID"""
    order = get_order(order_id)
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    return OrderResponse(
        order_id=order["order_id"],
        product_id=order["product_id"],
        quantity=order["quantity"],
        customer_email=order["customer_email"],
        status=order["status"]
    )


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "order-service"}


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("SERVICE_PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)

