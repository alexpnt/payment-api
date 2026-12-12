from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum


class CartStatus(StrEnum):  # CHECK on carts.status
    ACTIVE = "active"
    CHECKED_OUT = "checked_out"
    ABANDONED = "abandoned"


class PaymentStatus(StrEnum):  # CHECK on payments.status
    PENDING = "pending"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


@dataclass(frozen=True)
class Money:
    amount: Decimal
    currency: str


@dataclass(frozen=True)
class CartLine:
    quantity: int
    unit_price: Decimal
    currency: str
