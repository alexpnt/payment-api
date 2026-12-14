"""Mock payment provider."""

from payment_api.domain.models import ChargeRequest, ChargeResult


def charge(request: ChargeRequest) -> ChargeResult:
    """
    Mock provider: Token based charge outcomes:
    - decline (example: tok_test_decline): Decline the charge
    - anything (example: tok_test_visa): Accept the charge
    """
    reference = f"mock_{request.payment_id}"

    if "decline" in request.provider_token:
        return ChargeResult(
            succeeded=False,
            provider_reference=reference,
            failure_reason="card_declined",
        )
    return ChargeResult(succeeded=True, provider_reference=reference)
