package com.acme.shoporders.checkout.infrastructure.client;

import com.acme.shoporders.checkout.domain.ports.Payments;
import java.util.Map;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestClient;

@Component
class PaymentsClient implements Payments {

    static final String NAME = "shop-payments";

    private final RestClient http;

    @org.springframework.beans.factory.annotation.Autowired
    PaymentsClient(@Value("${shop.payments.url}") String url) {
        this(Downstream.client(url).build());
    }

    PaymentsClient(RestClient http) {
        this.http = http;
    }

    @Override
    public boolean charge(String orderId, long amountCents, String cardNumber) {
        try {
            return http.post().uri("/api/payments").body(Map.of(
                            "orderId", orderId, "amountCents", amountCents,
                            "cardNumber", cardNumber == null ? "" : cardNumber))
                    .exchange((request, response) -> {
                        int status = response.getStatusCode().value();
                        if (status == 201 || status == 200) {
                            return true;
                        }
                        if (status == 402) {
                            return false;
                        }
                        Map<?, ?> body = response.bodyTo(Map.class);
                        if (status == 400) {
                            throw new IllegalArgumentException(body == null ? "Invalid card"
                                    : String.valueOf(body.get("error")));
                        }
                        throw Downstream.unavailable(NAME, body, "it answered " + status);
                    });
        } catch (ResourceAccessException e) {
            throw Downstream.unavailable(NAME, null, "it does not answer");
        }
    }
}
