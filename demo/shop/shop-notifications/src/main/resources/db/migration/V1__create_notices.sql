-- Notices to customers about their orders (module notices). One per order and kind.
CREATE TABLE notice (
    id         BIGSERIAL    PRIMARY KEY,
    email      VARCHAR(200) NOT NULL,
    order_id   VARCHAR(40)  NOT NULL,
    kind       VARCHAR(30)  NOT NULL,
    text       VARCHAR(500) NOT NULL,
    created_at TIMESTAMPTZ  NOT NULL,
    UNIQUE (order_id, kind)
);

CREATE INDEX notice_by_email ON notice (email, created_at DESC);
