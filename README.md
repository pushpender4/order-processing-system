# Order Processing System

A beginner-friendly microservice-based backend system built with Python, FastAPI, and PostgreSQL.

## Architecture

This project consists of 3 microservices:

1. **order-service** (Port 8000) - Public API entry point
   - Handles order creation and retrieval
   - Communicates with inventory-service and notification-service

2. **inventory-service** (Port 8001) - Internal service
   - Manages product inventory and stock
   - Handles stock reservation

3. **notification-service** (Port 8002) - Internal service
   - Handles notifications/logging for order events

All services share a PostgreSQL database and communicate via HTTP REST APIs over Docker's internal network.

## Tech Stack

- Python 3.11
- FastAPI
- PostgreSQL (raw SQL, no ORM)
- Docker & Docker Compose
- psycopg2 for database connections

## Prerequisites

- Docker Desktop (or Docker Engine + Docker Compose)
- Git

## Getting Started

1. **Clone the repository** (if applicable) or navigate to the project directory

2. **Copy environment variables**:
   ```bash
   cp .env.example .env
   ```
   (Optional: Edit `.env` if you want to change default values)

3. **Build and start all services**:
   ```bash
   docker compose up --build
   ```

4. **Verify services are running**:
   - Check Docker containers: `docker ps`
   - All 4 containers should be running (postgres, order-service, inventory-service, notification-service)

## API Endpoints

### Order Service (Public API - Port 8000)

#### Create an Order
```bash
curl -X POST "http://localhost:8000/orders" \
  -H "Content-Type: application/json" \
  -d '{
    "product_id": "prod-001",
    "quantity": 2,
    "customer_email": "customer@example.com"
  }'
```

#### Get Order by ID
```bash
curl -X GET "http://localhost:8000/orders/{order_id}"
```

### Inventory Service (Internal - Port 8001)

#### Get Inventory for Product
```bash
curl -X GET "http://localhost:8001/inventory/prod-001"
```

#### Reserve Stock
```bash
curl -X POST "http://localhost:8001/inventory/reserve" \
  -H "Content-Type: application/json" \
  -d '{
    "product_id": "prod-001",
    "quantity": 2
  }'
```

### Notification Service (Internal - Port 8002)

#### Send Notification
```bash
curl -X POST "http://localhost:8002/notify" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Order created successfully",
    "recipient": "customer@example.com"
  }'
```

## How Services Communicate

1. **Client** → `order-service` (public endpoint)
2. **order-service** → `inventory-service` (check/reserve stock)
3. **order-service** → `notification-service` (send notification)
4. All services → **PostgreSQL** (read/write data)

Services communicate using Docker service names:
- `http://inventory-service:8001`
- `http://notification-service:8002`

## Database Schema

The system automatically creates the following tables on startup:

- **orders**: Stores order information
- **inventory**: Stores product inventory data
- **notifications**: Logs all notifications

## Testing the System

1. **Start all services**: `docker compose up --build`

2. **Create an order**:
   ```bash
   curl -X POST "http://localhost:8000/orders" \
     -H "Content-Type: application/json" \
     -d '{
       "product_id": "prod-001",
       "quantity": 2,
       "customer_email": "test@example.com"
     }'
   ```

3. **Check the response** - You should receive an order ID

4. **View logs** to see inter-service communication:
   ```bash
   docker compose logs -f
   ```

## Project Structure

```
order-processing-system/
├── docker-compose.yml
├── .env.example
├── README.md
├── order-service/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── main.py
│   └── db.py
├── inventory-service/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── main.py
│   └── db.py
└── notification-service/
    ├── Dockerfile
    ├── requirements.txt
    ├── main.py
    └── db.py
```

## Stopping the Services

```bash
docker compose down
```

To remove volumes (database data):
```bash
docker compose down -v
```

## Notes

- All services use raw SQL queries (no ORM)
- Database tables are created automatically on service startup
- Services are containerized and communicate via Docker network
- Only `order-service` is exposed to the host machine
- Environment variables are used for all configuration

