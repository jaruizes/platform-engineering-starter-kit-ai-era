package com.acme.shopbff.storefront.infrastructure.client;

import com.acme.shopbff.storefront.domain.exceptions.RequestRejectedException;
import com.acme.shopbff.storefront.domain.model.CartLine;
import com.acme.shopbff.storefront.domain.model.Notice;
import com.acme.shopbff.storefront.domain.model.PlacedOrder;
import com.acme.shopbff.storefront.domain.model.Product;
import com.acme.shopbff.storefront.domain.model.Shipment;
import com.acme.shopbff.storefront.domain.ports.Catalog;
import com.acme.shopbff.storefront.domain.ports.Notices;
import com.acme.shopbff.storefront.domain.ports.Orders;
import com.acme.shopbff.storefront.domain.ports.Shipments;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.web.client.RestClient;

/** The clients of the shop's services, by their Service name in the environment. */
@Configuration
class ShopClients {

    @Bean
    Catalog catalog(@Value("${shop.inventory.url}") String url) {
        return catalog(Downstream.client(url).build());
    }

    @Bean
    Orders orders(@Value("${shop.orders.url}") String url) {
        return orders(Downstream.client(url).build());
    }

    @Bean
    Shipments shipments(@Value("${shop.shipments.url}") String url) {
        return shipments(Downstream.client(url).build());
    }

    @Bean
    Notices notices(@Value("${shop.notifications.url}") String url) {
        return notices(Downstream.client(url).build());
    }

    static Catalog catalog(RestClient http) {
        return () -> Http.call("shop-inventory", http.get().uri("/api/products"),
                new ParameterizedTypeReference<List<Product>>() {
                });
    }

    static Orders orders(RestClient http) {
        return new Orders() {
            @Override
            public PlacedOrder place(String email, String cardNumber, List<CartLine> lines) {
                return Http.call("shop-orders", http.post().uri("/api/orders")
                        .body(Map.of("email", email == null ? "" : email,
                                "cardNumber", cardNumber == null ? "" : cardNumber,
                                "lines", lines == null ? List.of() : lines)),
                        new ParameterizedTypeReference<PlacedOrder>() {
                        });
            }

            @Override
            public PlacedOrder order(String id) {
                return Http.call("shop-orders", http.get().uri("/api/orders/{id}", id),
                        new ParameterizedTypeReference<PlacedOrder>() {
                        });
            }
        };
    }

    static Shipments shipments(RestClient http) {
        return orderId -> {
            try {
                return Optional.of(Http.call("shop-shipments", http.get().uri("/api/shipments/{id}", orderId),
                        new ParameterizedTypeReference<Shipment>() {
                        }));
            } catch (RequestRejectedException e) {
                if (e.reason() == RequestRejectedException.Reason.NOT_FOUND) {
                    return Optional.empty();
                }
                throw e;
            }
        };
    }

    static Notices notices(RestClient http) {
        return email -> Http.call("shop-notifications", http.get().uri(b -> b.path("/api/notices")
                        .queryParam("email", email).build()),
                new ParameterizedTypeReference<List<Notice>>() {
                });
    }
}
