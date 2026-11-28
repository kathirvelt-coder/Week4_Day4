
from unittest.mock import patch, MagicMock

from app.services.crm_tool import get_customer_details
from app.services.order_tool import (
    get_order_status,
    get_customer_orders
)


# ==========================================
# CRM TOOL UNIT TESTS
# ==========================================

@patch("app.services.crm_tool.session.get")
def test_crm_customer_success(mock_get):
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "customer_id": 3,
        "name": "Arun",
        "plan": "Premium"
    }

    mock_get.return_value = mock_response

    result = get_customer_details(3)

    assert result["success"] is True
    assert result["customer"]["name"] == "Arun"
    assert result["customer"]["plan"] == "Premium"


@patch("app.services.crm_tool.session.get")
def test_crm_customer_not_found(mock_get):
    mock_response = MagicMock()
    mock_response.status_code = 404

    mock_get.return_value = mock_response

    result = get_customer_details(999)

    assert result["success"] is False
    assert "not found" in result["error"].lower()


# ==========================================
# ORDER TOOL UNIT TESTS
# ==========================================

@patch("app.services.order_tool.get_db_connection")
def test_order_status_success(mock_connection):
    mock_conn = MagicMock()
    mock_cursor = MagicMock()

    mock_connection.return_value = mock_conn
    mock_conn.cursor.return_value.__enter__.return_value = mock_cursor

    mock_cursor.fetchone.return_value = {
        "order_id": 1042,
        "customer_id": 5,
        "status": "Shipped"
    }

    result = get_order_status(1042)

    assert result["order_id"] == 1042
    assert result["status"] == "Shipped"
    mock_cursor.execute.assert_called_once()


@patch("app.services.order_tool.get_db_connection")
def test_order_not_found(mock_connection):
    mock_conn = MagicMock()
    mock_cursor = MagicMock()

    mock_connection.return_value = mock_conn
    mock_conn.cursor.return_value.__enter__.return_value = mock_cursor

    mock_cursor.fetchone.return_value = None

    result = get_order_status(9999)

    assert result == {"error": "Order 9999 not found"}


@patch("app.services.order_tool.get_db_connection")
def test_customer_orders_success(mock_connection):
    mock_conn = MagicMock()
    mock_cursor = MagicMock()

    mock_connection.return_value = mock_conn
    mock_conn.cursor.return_value.__enter__.return_value = mock_cursor

    mock_cursor.fetchall.return_value = [
        {
            "order_id": 1042,
            "customer_id": 5,
            "status": "Shipped"
        },
        {
            "order_id": 1037,
            "customer_id": 5,
            "status": "Delivered"
        }
    ]

    result = get_customer_orders(5)

    assert len(result) == 2
    assert result[0]["order_id"] == 1042
    assert result[1]["order_id"] == 1037


# ==========================================
# INPUT VALIDATION TESTS
# ==========================================

def test_invalid_order_id():
    result = get_order_status(-1)

    assert result == {"error": "Invalid order ID"}

def test_invalid_customer_id():
    result = get_customer_orders(0)

    assert result == {"error": "Invalid customer ID"}
