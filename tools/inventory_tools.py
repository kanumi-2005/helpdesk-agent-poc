import json
from pathlib import Path

from langchain_core.tools import tool


DATA_DIR = Path(__file__).resolve().parent.parent / "data"


@tool
def lookup_inventory(product_name: str) -> str:
    """Look up product availability and stock quantity.

    Args:
        product_name: The product name to search for.
    """
    file_path = DATA_DIR / "inventory.json"

    with file_path.open("r", encoding="utf-8") as file:
        inventory = json.load(file)

    for product in inventory:
        if product["product_name"].lower() == product_name.strip().lower():
            result = {
                **product,
                "available": product["stock"] > 0,
            }
            return json.dumps(result, ensure_ascii=False)

    return f"Product {product_name} was not found."
