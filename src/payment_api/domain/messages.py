"""Error messages returned to API clients."""

CART_NOT_FOUND = "Cart not found"
CART_EMPTY = "Cart is empty"
CART_MIXED_CURRENCIES = "Cart mixes currencies"
CART_TOTAL_NOT_POSITIVE = "Cart total must be above zero"
CART_NOT_ACTIVE = "Cart is {status}"
NO_DEFAULT_PAYMENT_METHOD = "The cart owner has no default payment method"
PAYMENT_ALREADY_IN_PROGRESS = "A payment for this cart is already in progress"
