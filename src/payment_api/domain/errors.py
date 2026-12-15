class CartNotFoundError(Exception):
    """The cart does not exist."""


class CartNotPayableError(Exception):
    """The cart cannot be paid in its current state."""


class PaymentProviderError(Exception):
    """The provider gave no answer, so the charge may or may not have happened."""
