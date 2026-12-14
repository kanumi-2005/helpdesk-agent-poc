from schemas.customer_request import CustomerRequest

# Example 1: Order status inquiry
data = {
    "intent": "order_status",
    "order_id": "ORD1001",
    "phone": "0901234567"
}

request = CustomerRequest.model_validate(data)

print(request.model_dump_json(indent=2))


# Example 2: Product availability inquiry
data = {
    "intent": "product_availability",
    "order_id": None,
    "phone": None
}

request = CustomerRequest.model_validate(data)

print(request.model_dump_json(indent=2))
