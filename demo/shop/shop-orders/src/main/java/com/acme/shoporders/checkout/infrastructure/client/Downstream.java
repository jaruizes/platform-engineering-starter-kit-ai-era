package com.acme.shoporders.checkout.infrastructure.client;

import com.acme.shoporders.checkout.domain.exceptions.DependencyUnavailableException;
import java.net.http.HttpClient;
import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import org.springframework.http.client.JdkClientHttpRequestFactory;
import org.springframework.web.client.RestClient;

/** What every HTTP client of this service shares: short timeouts and the error chain. */
final class Downstream {

    private Downstream() {
    }

    /** A RestClient that gives up quickly: a dependency that does not answer is a failing one. */
    static RestClient.Builder client(String baseUrl) {
        JdkClientHttpRequestFactory factory = new JdkClientHttpRequestFactory(
                HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(2)).build());
        factory.setReadTimeout(Duration.ofSeconds(5));
        return RestClient.builder().baseUrl(baseUrl).requestFactory(factory);
    }

    /**
     * The dependency failed: the chain starts with it and continues with what
     * it said failed below it (its own "chain"), so the caller sees the root cause.
     */
    static DependencyUnavailableException unavailable(String dependency, Map<?, ?> body, String reason) {
        List<String> chain = new ArrayList<>();
        chain.add(dependency);
        if (body != null && body.get("chain") instanceof List<?> below) {
            below.forEach(piece -> chain.add(String.valueOf(piece)));
        }
        return new DependencyUnavailableException(dependency, chain, reason);
    }
}
