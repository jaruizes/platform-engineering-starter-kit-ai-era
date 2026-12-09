package com.acme.shopshipments.delivery.infrastructure.persistence;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import java.time.Instant;

@Entity
@Table(name = "shipment")
public class ShipmentEntity {

    @Id
    @Column(name = "order_id")
    private String orderId;

    @Column(nullable = false)
    private String email;

    @Column(nullable = false)
    private String carrier;

    @Column(name = "tracking_code", nullable = false)
    private String trackingCode;

    @Column(name = "dispatched_at", nullable = false)
    private Instant dispatchedAt;

    protected ShipmentEntity() {
    }

    ShipmentEntity(String orderId, String email, String carrier, String trackingCode, Instant dispatchedAt) {
        this.orderId = orderId;
        this.email = email;
        this.carrier = carrier;
        this.trackingCode = trackingCode;
        this.dispatchedAt = dispatchedAt;
    }

    String getOrderId() {
        return orderId;
    }

    String getEmail() {
        return email;
    }

    String getCarrier() {
        return carrier;
    }

    String getTrackingCode() {
        return trackingCode;
    }

    Instant getDispatchedAt() {
        return dispatchedAt;
    }
}
