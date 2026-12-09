package com.acme.shopshipments.delivery.domain.ports;

import com.acme.shopshipments.delivery.domain.model.Shipment;
import java.util.Optional;

public interface ShipmentRepository {

    Optional<Shipment> findByOrderId(String orderId);

    void save(Shipment shipment);
}
