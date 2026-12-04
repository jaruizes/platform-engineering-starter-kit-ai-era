package com.acme.shopnotifications.notices.infrastructure.messaging;

import com.acme.shopnotifications.notices.business.NoticeService;
import org.springframework.kafka.annotation.KafkaListener;
import org.springframework.stereotype.Component;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.json.JsonMapper;

/** Consumes order-paid (shop-orders) and shipment-dispatched (shop-shipments). */
@Component
class OrderEventsListener {

    private final NoticeService notices;
    private final JsonMapper json;

    OrderEventsListener(NoticeService notices, JsonMapper json) {
        this.notices = notices;
        this.json = json;
    }

    @KafkaListener(topics = "order-paid")
    void onOrderPaid(String payload) {
        JsonNode e = json.readTree(payload);
        notices.orderPaid(e.path("email").asString(), e.path("orderId").asString(), e.path("totalCents").asLong());
    }

    @KafkaListener(topics = "shipment-dispatched")
    void onShipmentDispatched(String payload) {
        JsonNode e = json.readTree(payload);
        notices.shipmentDispatched(e.path("email").asString(), e.path("orderId").asString(),
                e.path("carrier").asString(), e.path("trackingCode").asString());
    }
}
