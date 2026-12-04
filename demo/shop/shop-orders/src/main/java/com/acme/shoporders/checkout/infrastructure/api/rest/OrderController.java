package com.acme.shoporders.checkout.infrastructure.api.rest;

import com.acme.shoporders.checkout.business.PlaceOrderService;
import com.acme.shoporders.checkout.domain.model.Order;
import com.acme.shoporders.checkout.domain.model.WantedLine;
import java.util.List;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@RestController
class OrderController {

    private final PlaceOrderService orders;

    OrderController(PlaceOrderService orders) {
        this.orders = orders;
    }

    @PostMapping("/api/orders")
    @ResponseStatus(HttpStatus.CREATED)
    OrderResponse place(@RequestBody PlaceOrderRequest request) {
        List<WantedLine> lines = request.lines() == null ? List.of()
                : request.lines().stream().map(l -> new WantedLine(l.sku(), l.quantity())).toList();
        return OrderResponse.of(orders.place(request.email(), request.cardNumber(), lines));
    }

    @GetMapping("/api/orders/{id}")
    OrderResponse order(@PathVariable String id) {
        return OrderResponse.of(orders.order(id));
    }

    @GetMapping("/api/orders")
    List<OrderResponse> ordersOf(@RequestParam String email) {
        return orders.ordersOf(email).stream().map(OrderResponse::of).toList();
    }

    record PlaceOrderRequest(String email, String cardNumber, List<Line> lines) {
        record Line(String sku, int quantity) {
        }
    }

    record OrderResponse(String id, String email, String status, long totalCents, List<Line> lines,
            String placedAt) {
        record Line(String sku, String name, int quantity, long unitPriceCents) {
        }

        static OrderResponse of(Order o) {
            return new OrderResponse(o.id(), o.email(), o.status().name(), o.totalCents(), o.lines().stream()
                    .map(l -> new Line(l.sku(), l.name(), l.quantity(), l.unitPriceCents())).toList(),
                    o.placedAt().toString());
        }
    }
}
