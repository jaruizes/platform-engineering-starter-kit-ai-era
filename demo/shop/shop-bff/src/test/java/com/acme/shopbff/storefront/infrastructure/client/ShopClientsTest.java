package com.acme.shopbff.storefront.infrastructure.client;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.requestTo;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withStatus;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withSuccess;

import com.acme.shopbff.storefront.domain.exceptions.DependencyUnavailableException;
import com.acme.shopbff.storefront.domain.exceptions.RequestRejectedException;
import com.acme.shopbff.storefront.domain.model.CartLine;
import java.util.List;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.web.client.RestClient;

class ShopClientsTest {

    private final RestClient.Builder builder = RestClient.builder().baseUrl("http://dependency");
    private final MockRestServiceServer server = MockRestServiceServer.bindTo(builder).build();

    @Test
    void productsComeFromInventory() {
        server.expect(requestTo("http://dependency/api/products")).andRespond(withSuccess(
                "[{\"sku\":\"MUG-01\",\"name\":\"Mug\",\"priceCents\":1290,\"available\":3}]",
                MediaType.APPLICATION_JSON));

        assertThat(ShopClients.catalog(builder.build()).products()).singleElement()
                .satisfies(p -> assertThat(p.available()).isEqualTo(3));
    }

    @Test
    void aFailingOrdersServiceGivesTheWholeChain() {
        server.expect(requestTo("http://dependency/api/orders")).andRespond(withStatus(HttpStatus.SERVICE_UNAVAILABLE)
                .contentType(MediaType.APPLICATION_JSON)
                .body("{\"error\":\"x\",\"chain\":[\"shop-inventory\",\"shop-inventory-db\"]}"));

        assertThatThrownBy(() -> ShopClients.orders(builder.build()).place("a@b", "4242", List.of(new CartLine("M", 1))))
                .isInstanceOfSatisfying(DependencyUnavailableException.class, e -> assertThat(e.chain())
                        .containsExactly("shop-orders", "shop-inventory", "shop-inventory-db"));
    }

    @Test
    void aDeclinedCardIsRejectedNotUnavailable() {
        server.expect(requestTo("http://dependency/api/orders")).andRespond(withStatus(HttpStatus.PAYMENT_REQUIRED)
                .contentType(MediaType.APPLICATION_JSON).body("{\"error\":\"The card was declined\"}"));

        assertThatThrownBy(() -> ShopClients.orders(builder.build()).place("a@b", "4000", List.of()))
                .isInstanceOfSatisfying(RequestRejectedException.class, e -> assertThat(e.reason())
                        .isEqualTo(RequestRejectedException.Reason.PAYMENT_DECLINED));
    }

    @Test
    void anOrderNotShippedYetHasNoShipment() {
        server.expect(requestTo("http://dependency/api/shipments/ORD-1")).andRespond(withStatus(HttpStatus.NOT_FOUND));

        assertThat(ShopClients.shipments(builder.build()).of("ORD-1")).isEmpty();
    }

    @Test
    void noticesAreAskedByEmail() {
        server.expect(requestTo("http://dependency/api/notices?email=a@b")).andRespond(withSuccess(
                "[{\"orderId\":\"ORD-1\",\"kind\":\"ORDER_PAID\",\"text\":\"t\",\"at\":\"now\"}]",
                MediaType.APPLICATION_JSON));

        assertThat(ShopClients.notices(builder.build()).of("a@b")).hasSize(1);
    }
}
