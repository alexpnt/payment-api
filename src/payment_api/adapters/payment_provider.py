"""Mock payment provider."""

from payment_api.domain.models import ChargeRequest, ChargeResult


def charge(request: ChargeRequest) -> ChargeResult:
    """Mock provider: charges every card."""
    reference = f"mock_{request.payment_id}"
    return ChargeResult(succeeded=True, provider_reference=reference)
