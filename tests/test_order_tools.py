import json

from tools.order_tools import lookup_order


def test_lookup_existing_order():
    result = lookup_order.invoke({"order_id": "ORD1001"})

    order = json.loads(result)

    assert order["order_id"] == "ORD1001"
    assert order["customer_name"] == "Nguyen Van A"
    assert order["status"] == "shipping"


def test_lookup_order_case_insensitive():
    result = lookup_order.invoke({"order_id": "ord1001"})

    order = json.loads(result)

    assert order["order_id"] == "ORD1001"


def test_lookup_nonexistent_order():
    result = lookup_order.invoke({"order_id": "ORD9999"})

    assert result == "Order ORD9999 was not found."
