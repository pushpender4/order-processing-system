import os
import psycopg2
from psycopg2.extras import RealDictCursor
import uuid
import time

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/orderdb")


def get_connection():
    """Get database connection with retry logic"""
    max_retries = 5
    retry_delay = 2
    
    for attempt in range(max_retries):
        try:
            return psycopg2.connect(DATABASE_URL)
        except psycopg2.OperationalError as e:
            if attempt < max_retries - 1:
                print(f"Database connection failed, retrying in {retry_delay}s... (attempt {attempt + 1}/{max_retries})")
                time.sleep(retry_delay)
            else:
                raise Exception(f"Failed to connect to database after {max_retries} attempts: {str(e)}")


def init_db():
    """Initialize database tables"""
    conn = get_connection()
    cur = conn.cursor()
    
    try:
        # Create notifications table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS notifications (
                notification_id VARCHAR(255) PRIMARY KEY,
                message TEXT NOT NULL,
                recipient VARCHAR(255) NOT NULL,
                order_id VARCHAR(255),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        conn.commit()
        print("Notifications table initialized successfully")
    except Exception as e:
        print(f"Error initializing database: {e}")
        conn.rollback()
    finally:
        cur.close()
        conn.close()


def log_notification(message: str, recipient: str, order_id: str = None) -> str:
    """Log a notification to the database"""
    conn = get_connection()
    cur = conn.cursor()
    
    try:
        notification_id = str(uuid.uuid4())
        
        cur.execute("""
            INSERT INTO notifications (notification_id, message, recipient, order_id)
            VALUES (%s, %s, %s, %s)
        """, (notification_id, message, recipient, order_id))
        
        conn.commit()
        return notification_id
    except Exception as e:
        conn.rollback()
        raise Exception(f"Failed to log notification: {str(e)}")
    finally:
        cur.close()
        conn.close()

