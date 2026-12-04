package com.acme.shoporders.checkout.infrastructure.persistence;

import com.acme.shoporders.checkout.domain.model.Order;
import com.acme.shoporders.checkout.domain.model.OrderLine;
import com.acme.shoporders.checkout.domain.model.OrderStatus;
import com.acme.shoporders.checkout.domain.ports.OrderRepository;
import java.util.List;
import java.util.Optional;
import org.springframework.stereotype.Component;

@Component
class JpaOrderRepository implements OrderRepository {

    private final OrderJpaRepository jpa;

    JpaOrderRepository(OrderJpaRepository jpa) {
        this.jpa = jpa;
    }

    @Override
    public void save(Order order) {
        jpa.save(toEntity(order));
    }

    @Override
    public Optional<Order> findById(String id) {
        return jpa.findById(id).map(JpaOrderRepository::toDomain);
    }

    @Override
    public List<Order> findByEmail(String email) {
        return jpa.findByEmailOrderByPlacedAtDesc(email).stream().map(JpaOrderRepository::toDomain).toList();
    }

    static OrderEntity toEntity(Order o) {
        return new OrderEntity(o.id(), o.email(), o.status().name(), o.placedAt(), o.lines().stream()
                .map(l -> new OrderLineEmbeddable(l.sku(), l.name(), l.quantity(), l.unitPriceCents()))
                .toList());
    }

    static Order toDomain(OrderEntity e) {
        return new Order(e.getId(), e.getEmail(), e.getLines().stream()
                .map(l -> new OrderLine(l.getSku(), l.getName(), l.getQuantity(), l.getUnitPriceCents()))
                .toList(), OrderStatus.valueOf(e.getStatus()), e.getPlacedAt());
    }
}
