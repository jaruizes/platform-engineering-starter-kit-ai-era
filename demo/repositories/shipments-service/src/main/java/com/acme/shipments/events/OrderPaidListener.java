package com.acme.shipments.events;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.kafka.annotation.KafkaListener;
import org.springframework.stereotype.Component;

import com.acme.shipments.shipment.Shipment;
import com.acme.shipments.shipment.ShipmentConflictException;
import com.acme.shipments.shipment.ShipmentService;

/** A paid order gets its shipment, with the carrier the customer chose. */
@Component
public class OrderPaidListener {

    public record OrderPaid(String orderId, String customerId, Shipment.Address shippingAddress,
                            String carrier) {}

    private static final Logger log = LoggerFactory.getLogger(OrderPaidListener.class);

    private final ShipmentService shipments;

    public OrderPaidListener(ShipmentService shipments) {
        this.shipments = shipments;
    }

    @KafkaListener(topics = "${shipments.topics.order-paid}", groupId = "shipments-service")
    public void onOrderPaid(OrderPaid event) {
        Shipment.Carrier carrier = event.carrier() == null
                ? Shipment.Carrier.CORREOS_EXPRESS : Shipment.Carrier.valueOf(event.carrier());
        try {
            shipments.create(event.orderId(), event.customerId(), event.shippingAddress(), carrier);
        } catch (ShipmentConflictException duplicate) {
            // The same event delivered twice.
            log.info("Order {} already has a shipment", event.orderId());
        }
    }
}
