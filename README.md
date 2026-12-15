# Payment API

Payment API built with Flask and PostgreSQL.

[![CI](https://github.com/alexpnt/solid-software-payment-api/actions/workflows/ci.yaml/badge.svg?branch=master)](https://github.com/alexpnt/solid-software-payment-api/actions/workflows/ci.yaml)

## Requirements

- [Docker](https://docs.docker.com/get-docker/) with Compose (Ports 7000 (API) and 5432 (database) free)
- [uv](https://docs.astral.sh/uv/), to run the API locally or run the tests
- [just](https://just.systems), optional, for shortcuts (`just up`, `just test` and more)

## Run with Docker

```bash
docker compose up --build --wait
docker compose exec api flask --app payment_api.app db upgrade
curl http://localhost:7000/health/ready
```

The curl request should get `{"status":"ok"}`. The first compose command creates the database and loads
the base tables and sample data from `db/init.sql`.
Stop with `docker compose down` (add `-v` to delete the data).

## Run the API locally

Run the API on your machine, with only the database in Docker.

```bash
uv sync
cp .env.example .env
docker compose stop api          # frees port 7000 if the Docker API is running
docker compose up -d --wait db
uv run --env-file .env flask --app payment_api.app db upgrade
uv run --env-file .env flask --app payment_api.app run --port 7000
```

## Test

```bash
uv run pytest
```

The tests start their own temporary PostgreSQL, so Docker must be running.

## Design

A payment runs in three steps:
1. A short transaction checks the cart and inserts a `pending` payment.
2. The card is charged outside of any transaction.
3. A second transaction records the result and checks out the cart.

Rollback safety: By first committing a pending payment as the first step, if a network call fails in the second step,
it is possible to resolve the process later because the payment record is there. One transaction around everything would also hold a connection during a network call and it would not be able to rollback a provider charge.

Double charge protection: A partial unique index allows a single `pending` or `succeeded` payment per cart. The insert
uses `ON CONFLICT DO NOTHING`. If the payment provider does not answer, the payment stays `pending` and blocks the cart
until the outcome is known, ensuring a charge is never repeated.

<div style="break-after: page"></div>

## Assumptions & Trade-offs

1. No authentication or authorisation.
2. The user pays with their default card and the user should have at most one. However, the schema does not enforce it. If there is no default card, a 409 is raised.
3. The total used is the sum of `quantity × unit_price` over the cart items, in one currency and above zero. It is a simplified version of the shop's real total service.
4. A cart is paid only once. Only after a decline the user can retry. Pending payments block new attempts until its outcome
is known.
5. The card is charged immediately, in one step (no authorisation hold). Refunds are not implemented.
6. Payment does not reserve stock. A real checkout would reserve stock before paying.
7. The cart service does not lock a cart that has a pending payment. This means there is a window where another caller could change items. This presents a risk where a customer could be charged for old cart contents.
8. A card used for a payment cannot be deleted because the payment references it.
9. Amounts are stored into two-decimal currencies (`NUMERIC(12, 2)`), as in the base schema. Declined cards raise `402`.
10. It is assumed the provider can look up a charge by our payment id, sent with every charge. It may also decline without a reason (optional `failure_reason`). This is important for potential reconciliation or refund jobs that would need to ask the provider for charges made in the past, using payment ids.

## Before moving to production

1. Authentication.
2. A unique index for one default card per user.
3. A provider timeout well under gunicorn's 30 s.
4. Locking carts during a payment and stock reservation.
5. Reconciliation jobs.
6. Observability and monitoring.

## Endpoints

| Endpoint | Purpose |
|---|---|
| `POST /carts/{cart_id}/payments` | Pay a cart with its owner's default card. No request body |
| `GET /health/live`, `GET /health/ready` | The app is running / it can reach the database (`503` if not) |

```bash
curl -i -X POST http://localhost:7000/carts/c1c1c1c1-c1c1-c1c1-c1c1-c1c1c1c1c1c1/payments
```

| Status | Meaning |
|---|---|
| `201` | Charged. The cart is `checked_out`|
| `202` | The provider gave no answer. The payment stays `pending` and blocks the cart until resolved|
| `402` | Card declined. Recorded as `failed`. The cart can be paid again|
| `404` | Unknown cart, or the id is not a UUID|
| `409` | The cart cannot be paid: not active, payment in progress, empty, mixed currencies, zero total, or no default card |
| `500` | Unexpected error|

`201`, `202` and `402` return the payment (`id`, `cart_id`, `status`, `amount`, `currency`,
`failure_reason`). Other errors return `{"error": "<reason>"}`.

**Mock provider** ([`payment_provider.py`](src/payment_api/adapters/payment_provider.py)): tokens containing
`decline` are declined, all others are charged.
**Schema:** [`payments` migration](migrations/versions/0f81fb84c5fe_payments_table.py).
