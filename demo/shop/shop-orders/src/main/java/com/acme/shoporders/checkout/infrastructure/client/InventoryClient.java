package com.acme.shoporders.checkout.infrastructure.client;

import com.acme.shoporders.checkout.domain.exceptions.OrderRejectedException;
import com.acme.shoporders.checkout.domain.model.OrderLine;
import com.acme.shoporders.checkout.domain.model.WantedLine;
import com.acme.shoporders.checkout.domain.ports.Inventory;
import java.util.List;
import java.util.Map;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestClient;

@Component
class InventoryClient implements Inventory {

    static final String NAME = "shop-inventory";

    private final RestClient http;

    @org.springframework.beans.factory.annotation.Autowired
    InventoryClient(@Value("${shop.inventory.url}") String url) {
        this(Downstream.client(url).build());
    }

    InventoryClient(RestClient http) {
        this.http = http;
    }

    @Override
    public List<OrderLine> reserve(String orderId, List<WantedLine> lines) {
        try {
            return http.post().uri("/api/reservations")
                    .body(new Reservation(orderId, lines.stream().map(l -> new Line(l.sku(), l.quantity(), null, 0))
                            .toList()))
                    .exchange((request, response) -> {
                        int status = response.getStatusCode().value();
                        if (status == 201 || status == 200) {
                            Reservation reserved = response.bodyTo(Reservation.class);
                            return reserved.lines().stream()
                                    .map(l -> new OrderLine(l.sku(), l.name(), l.quantity(), l.unitPriceCents()))
                                    .toList();
                        }
                        Map<?, ?> body = response.bodyTo(Map.class);
                        if (status == 409 || status == 404) {
                            throw new OrderRejectedException(OrderRejectedException.Reason.OUT_OF_STOCK,
                                    body == null ? "Not enough stock" : String.valueOf(body.get("error")));
                        }
                        throw Downstream.unavailable(NAME, body, "it answered " + status);
                    });
        } catch (ResourceAccessException e) {
            throw Downstream.unavailable(NAME, null, "it does not answer");
        }
    }

    record Reservation(String orderId, List<Line> lines) {
    }

    record Line(String sku, int quantity, String name, long unitPriceCents) {
    }
}
