package com.acme.shoporders.checkout.infrastructure.persistence;

import jakarta.persistence.Column;
import jakarta.persistence.Embeddable;

@Embeddable
public class OrderLineEmbeddable {

    @Column(nullable = false)
    private String sku;

    @Column(nullable = false)
    private String name;

    @Column(nullable = false)
    private int quantity;

    @Column(name = "unit_price_cents", nullable = false)
    private long unitPriceCents;

    protected OrderLineEmbeddable() {
    }

    OrderLineEmbeddable(String sku, String name, int quantity, long unitPriceCents) {
        this.sku = sku;
        this.name = name;
        this.quantity = quantity;
        this.unitPriceCents = unitPriceCents;
    }

    String getSku() {
        return sku;
    }

    String getName() {
        return name;
    }

    int getQuantity() {
        return quantity;
    }

    long getUnitPriceCents() {
        return unitPriceCents;
    }
}
