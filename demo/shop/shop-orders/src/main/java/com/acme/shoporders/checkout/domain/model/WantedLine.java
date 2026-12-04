package com.acme.shoporders.checkout.domain.model;

/** Units of a product the customer wants to buy. */
public record WantedLine(String sku, int quantity) {
}
