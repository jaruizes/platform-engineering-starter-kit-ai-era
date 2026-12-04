package com.acme.shopshipments.delivery.business;

import com.acme.shopshipments.delivery.domain.exceptions.ShipmentNotFoundException;
import com.acme.shopshipments.delivery.domain.model.Shipment;
import com.acme.shopshipments.delivery.domain.model.ShipmentDispatched;
import com.acme.shopshipments.delivery.domain.ports.EventOutbox;
import com.acme.shopshipments.delivery.domain.ports.ShipmentRepository;
import java.time.Clock;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/**
 * Ships every paid order once (order-paid can arrive more than once: the
 * second time does nothing) and announces it on shipment-dispatched.
 */
@Service
public class DispatchService {

    private final ShipmentRepository shipments;
    private final EventOutbox outbox;
    private final Clock clock;

    public DispatchService(ShipmentRepository shipments, EventOutbox outbox, Clock clock) {
        this.shipments = shipments;
        this.outbox = outbox;
        this.clock = clock;
    }

    @Transactional
    public Shipment orderPaid(String orderId, String email) {
        return shipments.findByOrderId(orderId).orElseGet(() -> {
            Shipment shipment = Shipment.dispatch(orderId, email, clock.instant());
            shipments.save(shipment);
            outbox.add(ShipmentDispatched.of(shipment));
            return shipment;
        });
    }

    @Transactional(readOnly = true)
    public Shipment shipmentOf(String orderId) {
        return shipments.findByOrderId(orderId).orElseThrow(() -> new ShipmentNotFoundException(orderId));
    }
}
