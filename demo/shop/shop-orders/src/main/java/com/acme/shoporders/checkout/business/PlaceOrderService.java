package com.acme.shoporders.checkout.business;

import com.acme.shoporders.checkout.domain.exceptions.OrderNotFoundException;
import com.acme.shoporders.checkout.domain.exceptions.OrderRejectedException;
import com.acme.shoporders.checkout.domain.model.Order;
import com.acme.shoporders.checkout.domain.model.OrderLine;
import com.acme.shoporders.checkout.domain.model.OrderStatus;
import com.acme.shoporders.checkout.domain.model.WantedLine;
import com.acme.shoporders.checkout.domain.ports.Inventory;
import com.acme.shoporders.checkout.domain.ports.OrderRepository;
import com.acme.shoporders.checkout.domain.ports.Payments;
import java.time.Clock;
import java.util.List;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/**
 * Places an order: reserves the stock (shop-inventory), charges the card
 * (shop-payments), then records the order and its order-paid event. Both
 * calls are synchronous because the customer waits for the answer; what
 * happens after the payment (shipping, notices) is asynchronous.
 */
@Service
public class PlaceOrderService {

    private final Inventory inventory;
    private final Payments payments;
    private final OrderBook book;
    private final OrderRepository orders;
    private final Clock clock;

    public PlaceOrderService(Inventory inventory, Payments payments, OrderBook book, OrderRepository orders,
            Clock clock) {
        this.inventory = inventory;
        this.payments = payments;
        this.book = book;
        this.orders = orders;
        this.clock = clock;
    }

    public Order place(String email, String cardNumber, List<WantedLine> wanted) {
        if (email == null || !email.contains("@")) {
            throw new IllegalArgumentException("An order needs the customer's email");
        }
        if (wanted == null || wanted.isEmpty()) {
            throw new IllegalArgumentException("An order needs at least one line");
        }
        String id = Order.newId();
        List<OrderLine> lines = inventory.reserve(id, wanted);
        Order order = new Order(id, email, lines, OrderStatus.PAID, clock.instant());
        if (!payments.charge(id, order.totalCents(), cardNumber)) {
            throw new OrderRejectedException(OrderRejectedException.Reason.PAYMENT_DECLINED,
                    "The card was declined");
        }
        book.recordPaid(order);
        return order;
    }

    @Transactional(readOnly = true)
    public Order order(String id) {
        return orders.findById(id).orElseThrow(() -> new OrderNotFoundException(id));
    }

    @Transactional(readOnly = true)
    public List<Order> ordersOf(String email) {
        return orders.findByEmail(email);
    }
}
