-- The shop's orders and their lines (module checkout).
CREATE TABLE orders (
    id        VARCHAR(40)  PRIMARY KEY,
    email     VARCHAR(200) NOT NULL,
    status    VARCHAR(20)  NOT NULL,
    placed_at TIMESTAMPTZ  NOT NULL
);

CREATE INDEX orders_by_email ON orders (email, placed_at DESC);

CREATE TABLE order_line (
    order_id         VARCHAR(40)  NOT NULL REFERENCES orders (id),
    position         INTEGER      NOT NULL,
    sku              VARCHAR(40)  NOT NULL,
    name             VARCHAR(200) NOT NULL,
    quantity         INTEGER      NOT NULL CHECK (quantity > 0),
    unit_price_cents BIGINT       NOT NULL,
    PRIMARY KEY (order_id, position)
);
