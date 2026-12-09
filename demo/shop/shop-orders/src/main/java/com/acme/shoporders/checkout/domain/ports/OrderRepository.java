package com.acme.shoporders.checkout.domain.ports;

import com.acme.shoporders.checkout.domain.model.Order;
import java.util.List;
import java.util.Optional;

public interface OrderRepository {

    void save(Order order);

    Optional<Order> findById(String id);

    List<Order> findByEmail(String email);
}
