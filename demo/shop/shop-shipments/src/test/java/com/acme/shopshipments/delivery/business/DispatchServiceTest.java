package com.acme.shopshipments.delivery.business;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.acme.shopshipments.delivery.domain.exceptions.ShipmentNotFoundException;
import com.acme.shopshipments.delivery.domain.model.Shipment;
import com.acme.shopshipments.delivery.domain.model.ShipmentDispatched;
import com.acme.shopshipments.delivery.domain.ports.ShipmentRepository;
import java.time.Clock;
import java.time.Instant;
import java.time.ZoneOffset;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import org.junit.jupiter.api.Test;

class DispatchServiceTest {

    private final Map<String, Shipment> stored = new HashMap<>();
    private final List<ShipmentDispatched> events = new ArrayList<>();
    private final DispatchService dispatch = new DispatchService(new ShipmentRepository() {
        @Override
        public Optional<Shipment> findByOrderId(String orderId) {
            return Optional.ofNullable(stored.get(orderId));
        }

        @Override
        public void save(Shipment shipment) {
            stored.put(shipment.orderId(), shipment);
        }
    }, events::add, Clock.fixed(Instant.parse("2026-12-01T10:00:00Z"), ZoneOffset.UTC));

    @Test
    void givenAPaidOrder_whenItArrives_thenItIsShippedAndAnnounced() {
        Shipment shipment = dispatch.orderPaid("ORD-1", "ana@example.com");

        assertThat(shipment.trackingCode()).startsWith("TRK-");
        assertThat(dispatch.shipmentOf("ORD-1")).isEqualTo(shipment);
        assertThat(events).singleElement().extracting(ShipmentDispatched::orderId).isEqualTo("ORD-1");
    }

    @Test
    void givenTheSameOrderTwice_whenItArrivesAgain_thenItIsShippedOnce() {
        dispatch.orderPaid("ORD-2", "ana@example.com");
        dispatch.orderPaid("ORD-2", "ana@example.com");

        assertThat(events).hasSize(1);
    }

    @Test
    void anOrderNotShippedIsNotFound() {
        assertThatThrownBy(() -> dispatch.shipmentOf("ORD-3")).isInstanceOf(ShipmentNotFoundException.class);
        assertThatThrownBy(() -> dispatch.orderPaid(" ", "a@b")).isInstanceOf(IllegalArgumentException.class);
    }
}
