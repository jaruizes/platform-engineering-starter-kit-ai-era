package com.acme.shopbff.storefront.business;

import static org.assertj.core.api.Assertions.assertThat;

import com.acme.shopbff.storefront.domain.exceptions.DependencyUnavailableException;
import com.acme.shopbff.storefront.domain.model.PlacedOrder;
import com.acme.shopbff.storefront.domain.model.Shipment;
import com.acme.shopbff.storefront.domain.ports.Orders;
import java.util.List;
import java.util.Optional;
import org.junit.jupiter.api.Test;

class StorefrontServiceTest {

    private static final PlacedOrder ORDER = new PlacedOrder("ORD-1", "ana@example.com", "PAID", 1290,
            List.of(new PlacedOrder.Line("MUG-01", "Mug", 1, 1290)), "2026-12-01T10:00:00Z");

    private final Orders orders = new Orders() {
        @Override
        public PlacedOrder place(String email, String cardNumber, List<com.acme.shopbff.storefront.domain.model.CartLine> lines) {
            return ORDER;
        }

        @Override
        public PlacedOrder order(String id) {
            return ORDER;
        }
    };

    @Test
    void givenAShippedOrder_thenTrackingShowsTheShipment() {
        Shipment shipment = new Shipment("ORD-1", "DISPATCHED", "Mensajería Express", "TRK-1", "2026-12-01T10:01:00Z");
        var storefront = new StorefrontService(List::of, orders, id -> Optional.of(shipment), email -> List.of());

        assertThat(storefront.tracking("ORD-1").shipment()).isEqualTo(shipment);
        assertThat(storefront.checkout("ana@example.com", "4242", List.of())).isEqualTo(ORDER);
        assertThat(storefront.products()).isEmpty();
        assertThat(storefront.notices("ana@example.com")).isEmpty();
    }

    @Test
    void givenShipmentsDown_thenTrackingStillShowsTheOrderAndNamesWhatFails() {
        var storefront = new StorefrontService(List::of, orders, id -> {
            throw new DependencyUnavailableException("shop-shipments", List.of("shop-shipments", "shop-shipments-db"),
                    "it answered 503");
        }, email -> List.of());

        var tracking = storefront.tracking("ORD-1");

        assertThat(tracking.order()).isEqualTo(ORDER);
        assertThat(tracking.shipment()).isNull();
        assertThat(tracking.unavailable()).containsExactly("shop-shipments", "shop-shipments-db");
    }
}
