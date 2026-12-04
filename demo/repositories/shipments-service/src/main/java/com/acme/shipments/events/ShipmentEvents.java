package com.acme.shipments.events;

import java.time.Instant;
import java.util.UUID;

import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.stereotype.Component;

import com.acme.shipments.shipment.Shipment;

/** What the service tells other systems. The key of every message is the order id. */
@Component
public class ShipmentEvents {

    public record ShipmentCreated(UUID shipmentId, String orderId, String customerId, String carrier,
                                  String trackingCode, Instant createdAt) {}

    public record ShipmentStatusChanged(UUID shipmentId, String orderId, String previousStatus, String status,
                                        Instant changedAt) {}

    private final KafkaTemplate<String, Object> kafka;
    private final Topics topics;

    public ShipmentEvents(KafkaTemplate<String, Object> kafka, Topics topics) {
        this.kafka = kafka;
        this.topics = topics;
    }

    public void shipmentCreated(Shipment s) {
        kafka.send(topics.shipmentCreated(), s.orderId(), new ShipmentCreated(
                s.id(), s.orderId(), s.customerId(), s.carrier().name(), s.trackingCode(), s.createdAt()));
    }

    public void statusChanged(Shipment s, Shipment.Status previous) {
        kafka.send(topics.shipmentStatusChanged(), s.orderId(), new ShipmentStatusChanged(
                s.id(), s.orderId(), previous.name(), s.status().name(), s.updatedAt()));
    }
}
