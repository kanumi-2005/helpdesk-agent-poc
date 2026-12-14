
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Intent(str, Enum):
    ORDER_STATUS = "order_status"
    ORDER_INFORMATION = "order_information"
    PRODUCT_AVAILABILITY = "product_availability"
    STOCK_QUANTITY = "stock_quantity"
    ORDER_CANCELLATION = "order_cancellation"
    OTHER = "other"


class CustomerRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    intent: Intent = Field(
        description=(
            "One of the six supported intents: order_status, "
            "order_information, product_availability, "
            "stock_quantity, order_cancellation, or other."
        )
    )

    order_id: Optional[str] = Field(
        default=None,
        description="The order ID extracted from the customer message.",
    )

    phone: Optional[str] = Field(
        default=None,
        description="The customer's phone number, if provided.",
    )

    @field_validator("order_id")
    @classmethod
    def validate_order_id(cls, value):
        if value is not None and not value:
            raise ValueError("order_id cannot be empty")
        return value

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value):
        if value is not None:
            digits = "".join(c for c in value if c.isdigit())

            if not 9 <= len(digits) <= 11:
                raise ValueError("Invalid phone number")

        return value
