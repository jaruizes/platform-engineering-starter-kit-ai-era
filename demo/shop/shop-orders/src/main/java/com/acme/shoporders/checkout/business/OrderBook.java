package com.acme.shoporders.checkout.business;

import com.acme.shoporders.checkout.domain.model.Order;
import com.acme.shoporders.checkout.domain.model.OrderPaid;
import com.acme.shoporders.checkout.domain.ports.EventOutbox;
import com.acme.shoporders.checkout.domain.ports.OrderRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/** Records a paid order and its event together: both or neither (transactional outbox). */
@Service
public class OrderBook {

    private final OrderRepository orders;
    private final EventOutbox outbox;

    public OrderBook(OrderRepository orders, EventOutbox outbox) {
        this.orders = orders;
        this.outbox = outbox;
    }

    @Transactional
    public void recordPaid(Order order) {
        orders.save(order);
        outbox.add(OrderPaid.of(order));
    }
}
