package com.acme.shopbff.storefront.domain.model;

import java.util.List;

/**
 * Where an order is. The shipment is empty while it is not shipped, or when
 * shop-shipments does not answer: then {@code unavailable} names the failing
 * chain and the page still shows the order (the feature is degraded, not down).
 */
public record Tracking(PlacedOrder order, Shipment shipment, List<String> unavailable) {

    public Tracking {
        unavailable = List.copyOf(unavailable);
    }
}
