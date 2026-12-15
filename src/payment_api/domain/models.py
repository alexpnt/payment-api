from collections.abc import Callable
from dataclasses import dataclass, field
from decimal import Decimal
from enum import StrEnum
from uuid import UUID

##################################################
##### Check constraints used in the database #####
##################################################


class CartStatus(StrEnum):  # CHECK on carts.status
    ACTIVE = "active"
    CHECKED_OUT = "checked_out"
    ABANDONED = "abandoned"


class PaymentStatus(StrEnum):  # CHECK on payments.status
    PENDING = "pending"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


#####################################################################
##### Cart items (input) and Money (output) used for cart_total #####
#####################################################################


@dataclass(frozen=True)
class Money:
    amount: Decimal
    currency: str


@dataclass(frozen=True)
class CartLine:
    quantity: int
    unit_price: Decimal
    currency: str


##################################################
##### Payment contract for API and Services  #####
##################################################


@dataclass(frozen=True)
class Payment:
    id: UUID
    cart_id: UUID
    status: PaymentStatus
    amount: Decimal
    currency: str
    failure_reason: str | None


##################################################
##### Provider contract (request/response)   #####
##################################################


@dataclass(frozen=True)
class ChargeRequest:
    payment_id: UUID  # idempotency key
    provider_token: str = field(repr=False)  # avoid log leaks
    amount: Decimal
    currency: str


@dataclass(frozen=True)
class ChargeResult:
    succeeded: bool
    provider_reference: str | None
    failure_reason: str | None = None


# alias for the provider payment signature
type ChargeCard = Callable[[ChargeRequest], ChargeResult]
