package com.acme.shopshipments.delivery.domain.model;

import java.time.Instant;

/** The shipment of a paid order, with the code the customer follows it with. */
public record Shipment(String orderId, String email, String carrier, String trackingCode, Instant dispatchedAt) {

    public static Shipment dispatch(String orderId, String email, Instant at) {
        if (orderId == null || orderId.isBlank()) {
            throw new IllegalArgumentException("A shipment needs its order");
        }
        String code = "TRK-" + Integer.toHexString(orderId.hashCode() & 0xfffffff).toUpperCase();
        return new Shipment(orderId, email, "Mensajería Express", code, at);
    }
}
