package com.acme.shopbff.storefront.domain.model;

import java.util.List;

public record PlacedOrder(String id, String email, String status, long totalCents, List<Line> lines,
        String placedAt) {

    public record Line(String sku, String name, int quantity, long unitPriceCents) {
    }
}
