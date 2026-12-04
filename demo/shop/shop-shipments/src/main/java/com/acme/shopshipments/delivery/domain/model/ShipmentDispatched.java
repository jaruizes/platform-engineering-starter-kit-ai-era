package com.acme.shopshipments.delivery.domain.model;

import java.time.Instant;

/** Event: a shipment left the warehouse. Published on the topic shipment-dispatched. */
public record ShipmentDispatched(String orderId, String email, String carrier, String trackingCode,
        Instant dispatchedAt) {

    public static final String TOPIC = "shipment-dispatched";

    public static ShipmentDispatched of(Shipment s) {
        return new ShipmentDispatched(s.orderId(), s.email(), s.carrier(), s.trackingCode(), s.dispatchedAt());
    }
}
