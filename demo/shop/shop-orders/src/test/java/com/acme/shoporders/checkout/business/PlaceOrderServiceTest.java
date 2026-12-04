package com.acme.shoporders.checkout.business;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.acme.shoporders.checkout.domain.exceptions.DependencyUnavailableException;
import com.acme.shoporders.checkout.domain.exceptions.OrderRejectedException;
import com.acme.shoporders.checkout.domain.model.Order;
import com.acme.shoporders.checkout.domain.model.OrderLine;
import com.acme.shoporders.checkout.domain.model.OrderPaid;
import com.acme.shoporders.checkout.domain.model.WantedLine;
import com.acme.shoporders.checkout.domain.ports.OrderRepository;
import java.time.Clock;
import java.time.Instant;
import java.time.ZoneOffset;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import org.junit.jupiter.api.Test;

class PlaceOrderServiceTest {

    private final List<Order> saved = new ArrayList<>();
    private final List<OrderPaid> events = new ArrayList<>();
    private final OrderRepository repository = new OrderRepository() {
        @Override
        public void save(Order order) {
            saved.add(order);
        }

        @Override
        public Optional<Order> findById(String id) {
            return saved.stream().filter(o -> o.id().equals(id)).findFirst();
        }

        @Override
        public List<Order> findByEmail(String email) {
            return saved.stream().filter(o -> o.email().equals(email)).toList();
        }
    };
    private boolean inventoryUp = true;
    private boolean approve = true;

    private final PlaceOrderService service = new PlaceOrderService(
            (orderId, lines) -> {
                if (!inventoryUp) {
                    throw new DependencyUnavailableException("shop-inventory",
                            List.of("shop-inventory", "shop-inventory-db"), "it answered 503");
                }
                return lines.stream().map(l -> new OrderLine(l.sku(), "Mug", l.quantity(), 1290)).toList();
            },
            (orderId, amount, card) -> approve,
            new OrderBook(repository, events::add),
            repository,
            Clock.fixed(Instant.parse("2026-12-01T10:00:00Z"), ZoneOffset.UTC));

    @Test
    void givenStockAndAGoodCard_whenAnOrderIsPlaced_thenItIsPaidAndAnnounced() {
        Order order = service.place("ana@example.com", "4242424242424242", List.of(new WantedLine("MUG-01", 2)));

        assertThat(order.totalCents()).isEqualTo(2580);
        assertThat(service.order(order.id())).isEqualTo(order);
        assertThat(service.ordersOf("ana@example.com")).containsExactly(order);
        assertThat(events).singleElement().satisfies(e -> {
            assertThat(e.orderId()).isEqualTo(order.id());
            assertThat(e.totalCents()).isEqualTo(2580);
        });
    }

    @Test
    void givenADeclinedCard_whenAnOrderIsPlaced_thenNothingIsRecorded() {
        approve = false;

        assertThatThrownBy(() -> service.place("ana@example.com", "4000000000000000",
                List.of(new WantedLine("MUG-01", 1))))
                .isInstanceOf(OrderRejectedException.class);
        assertThat(saved).isEmpty();
        assertThat(events).isEmpty();
    }

    @Test
    void givenInventoryDown_whenAnOrderIsPlaced_thenTheFailingChainIsReported() {
        inventoryUp = false;

        assertThatThrownBy(() -> service.place("ana@example.com", "4242424242424242",
                List.of(new WantedLine("MUG-01", 1))))
                .isInstanceOfSatisfying(DependencyUnavailableException.class,
                        e -> assertThat(e.chain()).containsExactly("shop-inventory", "shop-inventory-db"));
        assertThat(saved).isEmpty();
    }

    @Test
    void invalidOrdersAreRefused() {
        assertThatThrownBy(() -> service.place("nope", "4242424242424242", List.of(new WantedLine("MUG-01", 1))))
                .isInstanceOf(IllegalArgumentException.class);
        assertThatThrownBy(() -> service.place("ana@example.com", "4242424242424242", List.of()))
                .isInstanceOf(IllegalArgumentException.class);
    }
}
