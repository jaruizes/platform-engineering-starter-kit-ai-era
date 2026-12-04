package com.acme.shopshipments.delivery.infrastructure.messaging;

import com.acme.shopshipments.delivery.business.DispatchService;
import org.springframework.kafka.annotation.KafkaListener;
import org.springframework.stereotype.Component;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.json.JsonMapper;

/** Consumes order-paid (published by shop-orders, contracts in its repository). */
@Component
class OrderPaidListener {

    private final DispatchService dispatch;
    private final JsonMapper json;

    OrderPaidListener(DispatchService dispatch, JsonMapper json) {
        this.dispatch = dispatch;
        this.json = json;
    }

    @KafkaListener(topics = "order-paid")
    void onOrderPaid(String payload) {
        JsonNode event = json.readTree(payload);
        dispatch.orderPaid(event.path("orderId").asString(), event.path("email").asString());
    }
}
