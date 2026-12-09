package com.acme.shoporders.checkout.domain.ports;

import com.acme.shoporders.checkout.domain.model.OrderPaid;

/** Where the events go, in the same transaction as the order: published to Kafka afterwards. */
public interface EventOutbox {

    void add(OrderPaid event);
}
