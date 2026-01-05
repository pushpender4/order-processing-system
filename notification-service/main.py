from fastapi import FastAPI
from pydantic import BaseModel
import os
from db import init_db, log_notification

app = FastAPI(title="Notification Service", version="1.0.0")


class NotificationRequest(BaseModel):
    message: str
    recipient: str
    order_id: str = None


class NotificationResponse(BaseModel):
    success: bool
    message: str
    notification_id: str = None


@app.on_event("startup")
async def startup():
    """Initialize database on startup"""
    init_db()


@app.post("/notify", response_model=NotificationResponse)
async def notify_endpoint(notification: NotificationRequest):
    """
    Send a notification.
    In a real system, this would send emails/SMS.
    For now, it just logs to console and database.
    """
    try:
        # Log notification to database
        notification_id = log_notification(
            message=notification.message,
            recipient=notification.recipient,
            order_id=notification.order_id
        )
        
        # Log to console (simulating notification sending)
        print(f"[NOTIFICATION] To: {notification.recipient}")
        print(f"[NOTIFICATION] Message: {notification.message}")
        if notification.order_id:
            print(f"[NOTIFICATION] Order ID: {notification.order_id}")
        print(f"[NOTIFICATION] Notification ID: {notification_id}")
        print("-" * 50)
        
        return NotificationResponse(
            success=True,
            message="Notification sent successfully",
            notification_id=notification_id
        )
    except Exception as e:
        print(f"Error sending notification: {e}")
        return NotificationResponse(
            success=False,
            message=f"Failed to send notification: {str(e)}"
        )


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "notification-service"}


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("SERVICE_PORT", 8002))
    uvicorn.run(app, host="0.0.0.0", port=port)

