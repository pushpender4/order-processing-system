import os
import psycopg2
from psycopg2.extras import RealDictCursor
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
    """Initialize database tables and seed initial data"""
    conn = get_connection()
    cur = conn.cursor()
    
    try:
        # Create inventory table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS inventory (
                product_id VARCHAR(255) PRIMARY KEY,
                total_stock INTEGER NOT NULL DEFAULT 0,
                reserved_stock INTEGER NOT NULL DEFAULT 0,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Insert some sample products if they don't exist
        sample_products = [
            ("prod-001", 100),
            ("prod-002", 50),
            ("prod-003", 200),
        ]
        
        for product_id, stock in sample_products:
            cur.execute("""
                INSERT INTO inventory (product_id, total_stock, reserved_stock)
                VALUES (%s, %s, 0)
                ON CONFLICT (product_id) DO NOTHING
            """, (product_id, stock))
        
        conn.commit()
        print("Inventory table initialized successfully")
    except Exception as e:
        print(f"Error initializing database: {e}")
        conn.rollback()
    finally:
        cur.close()
        conn.close()


def get_inventory(product_id: str) -> dict:
    """Get inventory information for a product"""
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    
    try:
        cur.execute("""
            SELECT product_id, 
                   (total_stock - reserved_stock) as available_stock, 
                   reserved_stock, 
                   total_stock
            FROM inventory
            WHERE product_id = %s
        """, (product_id,))
        
        result = cur.fetchone()
        if result:
            return dict(result)
        return None
    except Exception as e:
        raise Exception(f"Failed to get inventory: {str(e)}")
    finally:
        cur.close()
        conn.close()


def reserve_stock(product_id: str, quantity: int) -> dict:
    """Reserve stock for a product"""
    conn = get_connection()
    cur = conn.cursor()
    
    try:
        # Check current inventory
        cur.execute("""
            SELECT total_stock, reserved_stock, (total_stock - reserved_stock) as available_stock
            FROM inventory
            WHERE product_id = %s
            FOR UPDATE
        """, (product_id,))
        
        result = cur.fetchone()
        
        if not result:
            return {
                "success": False,
                "message": f"Product {product_id} not found"
            }
        
        total_stock, reserved_stock, available_stock = result
        
        if available_stock < quantity:
            return {
                "success": False,
                "message": f"Insufficient stock. Available: {available_stock}, Requested: {quantity}"
            }
        
        # Reserve the stock
        new_reserved = reserved_stock + quantity
        cur.execute("""
            UPDATE inventory
            SET reserved_stock = %s,
                updated_at = CURRENT_TIMESTAMP
            WHERE product_id = %s
        """, (new_reserved, product_id))
        
        conn.commit()
        
        # Get updated inventory
        updated_inventory = get_inventory(product_id)
        
        return {
            "success": True,
            "product_id": product_id,
            "reserved_quantity": quantity,
            "remaining_stock": updated_inventory["available_stock"]
        }
    except Exception as e:
        conn.rollback()
        return {
            "success": False,
            "message": f"Failed to reserve stock: {str(e)}"
        }
    finally:
        cur.close()
        conn.close()

