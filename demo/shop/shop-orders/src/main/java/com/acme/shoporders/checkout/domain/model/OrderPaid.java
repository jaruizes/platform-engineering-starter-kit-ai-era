package com.acme.shoporders.checkout.domain.model;

import java.time.Instant;
import java.util.List;

/** Event: an order was paid. Published on the topic order-paid (contracts/asyncapi.yaml). */
public record OrderPaid(String orderId, String email, long totalCents, List<Item> items, Instant paidAt) {

    public static final String TOPIC = "order-paid";

    public static OrderPaid of(Order order) {
        return new OrderPaid(order.id(), order.email(), order.totalCents(),
                order.lines().stream().map(l -> new Item(l.sku(), l.quantity())).toList(), order.placedAt());
    }

    public record Item(String sku, int quantity) {
    }
}
