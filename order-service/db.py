import os
import psycopg2
from psycopg2.extras import RealDictCursor
import uuid
from datetime import datetime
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
        # Create orders table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                order_id VARCHAR(255) PRIMARY KEY,
                product_id VARCHAR(255) NOT NULL,
                quantity INTEGER NOT NULL,
                customer_email VARCHAR(255) NOT NULL,
                status VARCHAR(50) DEFAULT 'created',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        conn.commit()
        print("Orders table initialized successfully")
    except Exception as e:
        print(f"Error initializing database: {e}")
        conn.rollback()
    finally:
        cur.close()
        conn.close()


def create_order(product_id: str, quantity: int, customer_email: str) -> str:
    """Create a new order and return order_id"""
    conn = get_connection()
    cur = conn.cursor()
    
    try:
        order_id = str(uuid.uuid4())
        
        cur.execute("""
            INSERT INTO orders (order_id, product_id, quantity, customer_email, status)
            VALUES (%s, %s, %s, %s, %s)
        """, (order_id, product_id, quantity, customer_email, "created"))
        
        conn.commit()
        return order_id
    except Exception as e:
        conn.rollback()
        raise Exception(f"Failed to create order: {str(e)}")
    finally:
        cur.close()
        conn.close()


def get_order(order_id: str) -> dict:
    """Get order by order_id"""
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    
    try:
        cur.execute("""
            SELECT order_id, product_id, quantity, customer_email, status, created_at
            FROM orders
            WHERE order_id = %s
        """, (order_id,))
        
        result = cur.fetchone()
        if result:
            return dict(result)
        return None
    except Exception as e:
        raise Exception(f"Failed to get order: {str(e)}")
    finally:
        cur.close()
        conn.close()

