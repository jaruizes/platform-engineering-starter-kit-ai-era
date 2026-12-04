package com.acme.shopbff.storefront.domain.ports;

import com.acme.shopbff.storefront.domain.model.Shipment;
import java.util.Optional;

/** shop-shipments: empty while the order is not shipped. */
public interface Shipments {

    Optional<Shipment> of(String orderId);
}
