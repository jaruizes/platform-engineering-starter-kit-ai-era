package com.acme.shopshipments.delivery.infrastructure.persistence;

import com.acme.shopshipments.delivery.domain.model.Shipment;
import com.acme.shopshipments.delivery.domain.ports.ShipmentRepository;
import java.util.Optional;
import org.springframework.stereotype.Component;

@Component
class JpaShipmentRepository implements ShipmentRepository {

    private final ShipmentJpaRepository jpa;

    JpaShipmentRepository(ShipmentJpaRepository jpa) {
        this.jpa = jpa;
    }

    @Override
    public Optional<Shipment> findByOrderId(String orderId) {
        return jpa.findById(orderId).map(e -> new Shipment(e.getOrderId(), e.getEmail(), e.getCarrier(),
                e.getTrackingCode(), e.getDispatchedAt()));
    }

    @Override
    public void save(Shipment s) {
        jpa.save(new ShipmentEntity(s.orderId(), s.email(), s.carrier(), s.trackingCode(), s.dispatchedAt()));
    }
}
