"""payments table

Revision ID: 0f81fb84c5fe
"""
from alembic import op

# revision identifiers, used by Alembic.
revision = '0f81fb84c5fe'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
       CREATE TABLE payments
       (
           id                 UUID PRIMARY KEY        DEFAULT gen_random_uuid(),
           cart_id            UUID           NOT NULL REFERENCES carts (id),
           payment_method_id  UUID           NOT NULL REFERENCES user_payment_methods (id),
           amount             NUMERIC(12, 2) NOT NULL CHECK (amount > 0),
           currency           CHAR(3)        NOT NULL,
           status             TEXT           NOT NULL DEFAULT 'pending'
               CHECK (status IN ('pending', 'succeeded', 'failed')),
           provider_reference TEXT,
           failure_reason     TEXT,
           created_at         TIMESTAMPTZ    NOT NULL DEFAULT NOW(),
           updated_at         TIMESTAMPTZ    NOT NULL DEFAULT NOW(),

           -- If payment succeeds, then provider_reference must not be null
           CONSTRAINT payments_succeeded_have_reference
               CHECK (status <> 'succeeded' OR provider_reference IS NOT NULL)
       )
    """)

    # One pending or succeeded payment per cart
    op.execute("""
       CREATE UNIQUE INDEX uq_payments_cart_id_pending_or_succeeded
           ON payments (cart_id) WHERE status IN ('pending', 'succeeded')
    """)


def downgrade():
    op.execute("DROP TABLE payments")
