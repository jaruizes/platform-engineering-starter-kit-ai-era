-- Shipments of the paid orders (module delivery). One per order.
CREATE TABLE shipment (
    order_id      VARCHAR(40)  PRIMARY KEY,
    email         VARCHAR(200) NOT NULL,
    carrier       VARCHAR(100) NOT NULL,
    tracking_code VARCHAR(40)  NOT NULL,
    dispatched_at TIMESTAMPTZ  NOT NULL
);
