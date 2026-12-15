#!/usr/bin/env bash

# Manual check of the payment endpoint. It starts from a fresh database, so it DELETES the local data.
set -o errexit   # stop at the first command that fails
set -o nounset   # an unset variable is an error
set -o pipefail  # a pipeline fails if any command in it fails

# start the stack with a fresh db
docker compose down -v
docker compose up --build --wait
docker compose exec api flask --app payment_api.app db upgrade

# Alice's sample cart:
# the first payment returns 201
# the second one is a double charge and returns 409
curl -i -X POST http://localhost:7000/carts/c1c1c1c1-c1c1-c1c1-c1c1-c1c1c1c1c1c1/payments
curl -i -X POST http://localhost:7000/carts/c1c1c1c1-c1c1-c1c1-c1c1-c1c1c1c1c1c1/payments

# Bob gets a cart and a card that declines: Should return 402
docker compose exec -T db psql -U app -d app -c "
INSERT INTO carts (id, user_id) VALUES
('b0b0b0b0-b0b0-b0b0-b0b0-b0b0b0b0b0b0', '22222222-2222-2222-2222-222222222222');
INSERT INTO cart_items (cart_id, product_id, quantity, unit_price) VALUES
('b0b0b0b0-b0b0-b0b0-b0b0-b0b0b0b0b0b0', 'bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb', 1, 89.99);
INSERT INTO user_payment_methods (user_id, provider_token, last_four, is_default) VALUES
('22222222-2222-2222-2222-222222222222', 'tok_test_bob_decline', '0002', TRUE);
"
curl -i -X POST http://localhost:7000/carts/b0b0b0b0-b0b0-b0b0-b0b0-b0b0b0b0b0b0/payments

# A cart that does not exist: 404
curl -i -X POST http://localhost:7000/carts/00000000-0000-0000-0000-000000000000/payments

# The stored payments: one succeeded and one failed
docker compose exec -T db psql -U app -d app -c "
SELECT cart_id, status, failure_reason FROM payments ORDER BY created_at
"
