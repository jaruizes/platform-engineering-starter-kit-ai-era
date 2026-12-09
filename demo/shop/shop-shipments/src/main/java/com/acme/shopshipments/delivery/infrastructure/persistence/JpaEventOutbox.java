package com.acme.shopshipments.delivery.infrastructure.persistence;

import com.acme.shopshipments.delivery.domain.model.ShipmentDispatched;
import com.acme.shopshipments.delivery.domain.ports.EventOutbox;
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
    public void add(ShipmentDispatched event) {
        outbox.add(ShipmentDispatched.TOPIC, event.orderId(), json.writeValueAsString(event));
    }
}
