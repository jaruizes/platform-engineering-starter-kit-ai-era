-- The products of the shop and their stock (module stock).
CREATE TABLE product (
    sku         VARCHAR(40)  PRIMARY KEY,
    name        VARCHAR(200) NOT NULL,
    price_cents BIGINT       NOT NULL CHECK (price_cents > 0),
    available   INTEGER      NOT NULL CHECK (available >= 0)
);

INSERT INTO product (sku, name, price_cents, available) VALUES
    ('MUG-01',  'Taza Platform Engineering', 1290, 120),
    ('TEE-01',  'Camiseta "Golden Paths, not golden cages"', 2490, 80),
    ('BOOK-01', 'Libro Team Topologies', 3200, 25),
    ('CAP-01',  'Gorra Kafka', 1890, 40);
