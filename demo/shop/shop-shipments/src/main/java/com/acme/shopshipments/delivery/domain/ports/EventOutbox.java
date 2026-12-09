package com.acme.shopshipments.delivery.domain.ports;

import com.acme.shopshipments.delivery.domain.model.ShipmentDispatched;

/** Where the events go, in the same transaction as the shipment: published to Kafka afterwards. */
public interface EventOutbox {

    void add(ShipmentDispatched event);
}
