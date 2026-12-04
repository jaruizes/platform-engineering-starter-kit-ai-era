package com.acme.shopbff.storefront.domain.model;

public record Shipment(String orderId, String status, String carrier, String trackingCode, String dispatchedAt) {
}
