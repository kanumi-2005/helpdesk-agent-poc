import json
from pathlib import Path

from langchain_core.tools import tool


DATA_DIR = Path(__file__).resolve().parent.parent / "data"


@tool
def lookup_order(order_id: str) -> str:
    """Look up an order using its order ID.

    Args:
        order_id: The order ID, for example ORD1001.
    """
    file_path = DATA_DIR / "orders.json"

    with file_path.open("r", encoding="utf-8") as file:
        orders = json.load(file)

    for order in orders:
        if order["order_id"].lower() == order_id.strip().lower():
            return json.dumps(order, ensure_ascii=False)

    return f"Order {order_id} was not found."
