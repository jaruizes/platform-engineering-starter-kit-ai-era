package com.acme.shoporders.checkout.domain.model;

import java.time.Instant;
import java.util.List;
import java.util.UUID;

/** An order of the shop: stock reserved and card charged. */
public record Order(String id, String email, List<OrderLine> lines, OrderStatus status, Instant placedAt) {

    public Order {
        lines = List.copyOf(lines);
    }

    public static String newId() {
        return "ORD-" + UUID.randomUUID().toString().substring(0, 8).toUpperCase();
    }

    public long totalCents() {
        return lines.stream().mapToLong(OrderLine::totalCents).sum();
    }
}
