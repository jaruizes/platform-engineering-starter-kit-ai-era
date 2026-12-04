package com.acme.shopinventory.stock.domain.model;

import com.acme.shopinventory.stock.domain.exceptions.OutOfStockException;

/** A product of the shop with the units left to sell. */
public record Product(String sku, String name, long priceCents, int available) {

    public Product {
        if (available < 0) {
            throw new IllegalArgumentException("available cannot be negative");
        }
    }

    /** The same product with {@code quantity} units fewer, or OutOfStock if there are not enough. */
    public Product reserve(int quantity) {
        if (quantity <= 0) {
            throw new IllegalArgumentException("quantity must be positive");
        }
        if (quantity > available) {
            throw new OutOfStockException(sku, quantity, available);
        }
        return new Product(sku, name, priceCents, available - quantity);
    }
}
