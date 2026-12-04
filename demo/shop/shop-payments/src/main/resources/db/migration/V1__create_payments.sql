-- Card payments of the shop's orders (module charges). One payment per order.
CREATE TABLE payment (
    order_id     VARCHAR(40) PRIMARY KEY,
    amount_cents BIGINT      NOT NULL CHECK (amount_cents > 0),
    card_last4   VARCHAR(4)  NOT NULL,
    status       VARCHAR(10) NOT NULL CHECK (status IN ('APPROVED', 'DECLINED')),
    charged_at   TIMESTAMPTZ NOT NULL
);
