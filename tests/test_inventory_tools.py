import json

from tools.inventory_tools import lookup_inventory


def test_lookup_available_product():
    result = lookup_inventory.invoke({
        "product_name": "Logitech MX Master 3S"
    })

    product = json.loads(result)

    assert product["product_name"] == "Logitech MX Master 3S"
    assert product["stock"] == 15
    assert product["available"] is True


def test_lookup_out_of_stock_product():
    result = lookup_inventory.invoke({
        "product_name": "Dell Monitor 27 inch"
    })

    product = json.loads(result)

    assert product["stock"] == 0
    assert product["available"] is False


def test_lookup_inventory_case_insensitive():
    result = lookup_inventory.invoke({
        "product_name": "logitech mx master 3s"
    })

    product = json.loads(result)

    assert product["product_name"] == "Logitech MX Master 3S"


def test_lookup_nonexistent_product():
    result = lookup_inventory.invoke({
        "product_name": "Unknown Product"
    })

    assert result == "Product Unknown Product was not found."
