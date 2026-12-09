package com.acme.shoporders.checkout.infrastructure.client;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.requestTo;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withStatus;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withSuccess;

import com.acme.shoporders.checkout.domain.exceptions.DependencyUnavailableException;
import com.acme.shoporders.checkout.domain.exceptions.OrderRejectedException;
import com.acme.shoporders.checkout.domain.model.WantedLine;
import java.util.List;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.web.client.RestClient;

class ClientsTest {

    private final RestClient.Builder builder = RestClient.builder().baseUrl("http://dependency");
    private final MockRestServiceServer server = MockRestServiceServer.bindTo(builder).build();

    @Test
    void inventoryReservesTheLines() {
        server.expect(requestTo("http://dependency/api/reservations")).andRespond(withStatus(HttpStatus.CREATED)
                .contentType(MediaType.APPLICATION_JSON)
                .body("{\"orderId\":\"o\",\"lines\":[{\"sku\":\"MUG-01\",\"name\":\"Mug\","
                        + "\"quantity\":2,\"unitPriceCents\":1290}]}"));

        var lines = new InventoryClient(builder.build()).reserve("o", List.of(new WantedLine("MUG-01", 2)));

        assertThat(lines).singleElement().satisfies(l -> assertThat(l.totalCents()).isEqualTo(2580));
    }

    @Test
    void inventoryWithoutStockRejectsTheOrder() {
        server.expect(requestTo("http://dependency/api/reservations")).andRespond(withStatus(HttpStatus.CONFLICT)
                .contentType(MediaType.APPLICATION_JSON).body("{\"error\":\"Not enough stock of MUG-01\"}"));

        assertThatThrownBy(() -> new InventoryClient(builder.build()).reserve("o", List.of(new WantedLine("MUG-01", 9))))
                .isInstanceOf(OrderRejectedException.class).hasMessageContaining("MUG-01");
    }

    @Test
    void aFailingInventoryNamesTheChainBelowIt() {
        server.expect(requestTo("http://dependency/api/reservations"))
                .andRespond(withStatus(HttpStatus.SERVICE_UNAVAILABLE).contentType(MediaType.APPLICATION_JSON)
                        .body("{\"chain\":[\"shop-inventory-db\"]}"));

        assertThatThrownBy(() -> new InventoryClient(builder.build()).reserve("o", List.of(new WantedLine("MUG-01", 1))))
                .isInstanceOfSatisfying(DependencyUnavailableException.class,
                        e -> assertThat(e.chain()).containsExactly("shop-inventory", "shop-inventory-db"));
    }

    @Test
    void paymentsApprovesOrDeclines() {
        server.expect(requestTo("http://dependency/api/payments")).andRespond(withSuccess());
        server.expect(requestTo("http://dependency/api/payments")).andRespond(withStatus(HttpStatus.PAYMENT_REQUIRED));
        PaymentsClient payments = new PaymentsClient(builder.build());

        assertThat(payments.charge("o", 100, "4242424242424242")).isTrue();
        assertThat(payments.charge("o", 100, "4000000000000000")).isFalse();
    }

    @Test
    void aFailingPaymentsServiceIsUnavailable() {
        server.expect(requestTo("http://dependency/api/payments")).andRespond(withStatus(HttpStatus.INTERNAL_SERVER_ERROR));

        assertThatThrownBy(() -> new PaymentsClient(builder.build()).charge("o", 100, "4242424242424242"))
                .isInstanceOfSatisfying(DependencyUnavailableException.class,
                        e -> assertThat(e.chain()).containsExactly("shop-payments"));
    }

    @Test
    void anUnreachableDependencyIsUnavailable() {
        PaymentsClient payments = new PaymentsClient(Downstream.client("http://127.0.0.1:9").build());

        assertThatThrownBy(() -> payments.charge("o", 100, "4242424242424242"))
                .isInstanceOf(DependencyUnavailableException.class).hasMessageContaining("does not answer");
    }
}
