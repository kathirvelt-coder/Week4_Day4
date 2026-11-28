
import os
from pathlib import Path
from contextlib import closing

import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

# Load environment variables from project root
PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


def get_db_connection():
    return psycopg2.connect(
        host=os.getenv("ORDER_DB_HOST"),
        port=os.getenv("ORDER_DB_PORT"),
        database=os.getenv("ORDER_DB_NAME"),
        user=os.getenv("ORDER_DB_USER"),
        password=os.getenv("ORDER_DB_PASSWORD"),
        connect_timeout=5
    )


def get_order_status(order_id: int):
    if not isinstance(order_id, int) or isinstance(order_id, bool) or order_id <= 0:
        return {"error": "Invalid order ID"}

    try:
        with closing(get_db_connection()) as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute(
                    """
                    SELECT order_id, customer_id, order_date, status,
                           shipping_date, delivery_date
                    FROM orders
                    WHERE order_id = %s
                    """,
                    (order_id,)
                )
                result = cursor.fetchone()

                if result is None:
                    return {"error": f"Order {order_id} not found"}

                return dict(result)

    except psycopg2.Error:
        return {"error": "Database query failed"}


def get_customer_orders(customer_id: int):
    if not isinstance(customer_id, int) or isinstance(customer_id, bool) or customer_id <= 0:
        return {"error": "Invalid customer ID"}

    try:
        with closing(get_db_connection()) as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute(
                    """
                    SELECT order_id, customer_id, order_date, status,
                           shipping_date, delivery_date
                    FROM orders
                    WHERE customer_id = %s
                    ORDER BY order_date DESC
                    """,
                    (customer_id,)
                )
                results = cursor.fetchall()
                return [dict(row) for row in results]

    except psycopg2.Error:
        return {"error": "Database query failed"}
