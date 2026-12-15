import threading
from concurrent.futures import ThreadPoolExecutor
from http import HTTPStatus

import pytest
from flask import Flask
from sqlalchemy import Engine

from payment_api.adapters import payment_provider
from payment_api.domain.errors import PaymentProviderError
from payment_api.domain.models import (
    ChargeCard,
    ChargeRequest,
    ChargeResult,
    PaymentStatus,
)
from tests.data.cart import create_cart
from tests.data.payment import payments_of

PROVIDER_WAIT_SECONDS = 5


class TestSecondRequestDuringACharge:
    """Test for multiple requests trying to pay the same cart.

    Test concurrency setup:
    - 2 worker threads (payment 1 and payment 2) submit payment requests to the same cart.
    - Instead of relying on randomness to create a concurrency scenario, this test
      follows a deterministic, well-controlled timeline, using events.
    - The race itself is handled by PostgreSQL's documented index guarantees.

    Timeline of events:
        main thread                  payment 1's thread        payment 2's thread

        creates payment 1 job -----> POST /carts/X/payments
        waits for charging event     commits pending payment on DB

        wakes up from charging <---- sets charging event
                                     waits for release event

        creates payment 2 job -------------------------------> POST /carts/X/payments
                                                               DB conflict: unique index
                                                               raises "already in progress"
        payment 2 result = 409 <------------------------------ 409 returned

        triggers release event ----> wakes from release event
                                     provider answers with charge
                                     updates payment and cart status on DB

        payment 1 result = 201 <---- 201 returned
    """

    @pytest.fixture
    def charging(self) -> threading.Event:
        """Set by the provider when a charge is in progress."""
        return threading.Event()

    @pytest.fixture
    def release(self) -> threading.Event:
        """Set by the test to let the paused charge finish."""
        return threading.Event()

    @pytest.fixture
    def charge(self, charging: threading.Event, release: threading.Event) -> ChargeCard:
        """Custom fixture: a provider that pauses mid-charge until released."""

        def pausing_provider(request: ChargeRequest) -> ChargeResult:
            # signals charging
            charging.set()

            # wait for a release event
            if not release.wait(timeout=PROVIDER_WAIT_SECONDS):
                # fail after PROVIDER_WAIT_SECONDS in case the release event was not triggered
                raise PaymentProviderError("The test never released the charge")

            # successful charge
            return payment_provider.charge(request)

        return pausing_provider

    def test_refuses_a_second_payment_while_the_first_is_charging(
        self,
        app: Flask,
        engine: Engine,
        charging: threading.Event,
        release: threading.Event,
    ) -> None:
        # Arrange
        cart_id = create_cart(engine)
        url = f"/carts/{cart_id}/payments"

        # Act
        # two threads: payment 1 and payment 2. Payment 2 runs while payment 1 is paused (charging)
        with ThreadPoolExecutor(max_workers=2) as pool:
            # thread 1: inserts the pending payment and calls the provider
            p1 = pool.submit(app.test_client().post, url)
            try:
                # thread 1: signals the charging event and waits for the release event
                assert charging.wait(timeout=PROVIDER_WAIT_SECONDS)

                # thread 2: tries to insert a new payment, but the index refuses it (raising 409)
                p2 = pool.submit(app.test_client().post, url)
                p2_response = p2.result(timeout=PROVIDER_WAIT_SECONDS)
            finally:
                # thread 1: wakes up and records the result (returning 201)
                release.set()
            p1_response = p1.result(timeout=PROVIDER_WAIT_SECONDS)

        # Assert
        assert p2_response.status_code == HTTPStatus.CONFLICT  # 2nd payment fails
        assert p2_response.json == {
            "error": "A payment for this cart is already in progress"
        }
        assert p1_response.status_code == HTTPStatus.CREATED  # 1st payment succeeded
        [payment] = payments_of(engine, cart_id)
        assert payment.status == PaymentStatus.SUCCEEDED
