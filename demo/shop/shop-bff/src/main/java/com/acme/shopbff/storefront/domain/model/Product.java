package com.acme.shopbff.storefront.domain.model;

public record Product(String sku, String name, long priceCents, int available) {
}
