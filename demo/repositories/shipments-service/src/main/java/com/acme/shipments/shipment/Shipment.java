package com.acme.shipments.shipment;

import java.time.Instant;
import java.util.UUID;

/** A parcel on its way to a customer. */
public record Shipment(
        UUID id,
        String orderId,
        String customerId,
        Address address,
        Carrier carrier,
        Status status,
        String trackingCode,
        Instant createdAt,
        Instant updatedAt) {

    public enum Carrier { SEUR, CORREOS_EXPRESS, DHL }

    public enum Status { PENDING, PICKED_UP, IN_TRANSIT, DELIVERED, RETURNED }

    public record Address(String name, String street, String city, String postalCode, String country) {}

    public Shipment withStatus(Status newStatus, Instant at) {
        return new Shipment(id, orderId, customerId, address, carrier, newStatus, trackingCode, createdAt, at);
    }
}
