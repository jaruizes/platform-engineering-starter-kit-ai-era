package com.acme.shoporders.checkout.infrastructure.persistence;

import com.acme.shoporders.checkout.domain.model.OrderPaid;
import com.acme.shoporders.checkout.domain.ports.EventOutbox;
import org.springframework.stereotype.Component;
import tools.jackson.databind.json.JsonMapper;

@Component
class JpaEventOutbox implements EventOutbox {

    private final OutboxStore outbox;
    private final JsonMapper json;

    JpaEventOutbox(OutboxStore outbox, JsonMapper json) {
        this.outbox = outbox;
        this.json = json;
    }

    @Override
    public void add(OrderPaid event) {
        outbox.add(OrderPaid.TOPIC, event.orderId(), json.writeValueAsString(event));
    }
}
