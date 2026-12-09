package com.acme.shopinventory.stock.domain.model;

/** Units reserved for an order, at the product's current price. */
public record ReservedLine(String sku, String name, int quantity, long unitPriceCents) {
}
