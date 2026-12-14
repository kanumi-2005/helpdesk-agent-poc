from tools.order_tools import lookup_order
from tools.inventory_tools import lookup_inventory


TOOLS = [
    lookup_order,
    lookup_inventory,
]

TOOL_REGISTRY = {
    tool.name: tool
    for tool in TOOLS
}
