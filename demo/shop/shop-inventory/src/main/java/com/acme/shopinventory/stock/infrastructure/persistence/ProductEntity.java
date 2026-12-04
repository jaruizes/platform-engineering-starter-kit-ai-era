package com.acme.shopinventory.stock.infrastructure.persistence;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

@Entity
@Table(name = "product")
public class ProductEntity {

    @Id
    private String sku;

    @Column(nullable = false)
    private String name;

    @Column(name = "price_cents", nullable = false)
    private long priceCents;

    @Column(nullable = false)
    private int available;

    protected ProductEntity() {
    }

    ProductEntity(String sku, String name, long priceCents, int available) {
        this.sku = sku;
        this.name = name;
        this.priceCents = priceCents;
        this.available = available;
    }

    String getSku() {
        return sku;
    }

    String getName() {
        return name;
    }

    long getPriceCents() {
        return priceCents;
    }

    int getAvailable() {
        return available;
    }
}
