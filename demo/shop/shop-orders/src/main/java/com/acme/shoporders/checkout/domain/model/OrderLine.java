package com.acme.shoporders.checkout.domain.model;

/** A line of an order, at the price the stock was reserved at. */
public record OrderLine(String sku, String name, int quantity, long unitPriceCents) {

    public long totalCents() {
        return unitPriceCents * quantity;
    }
}
