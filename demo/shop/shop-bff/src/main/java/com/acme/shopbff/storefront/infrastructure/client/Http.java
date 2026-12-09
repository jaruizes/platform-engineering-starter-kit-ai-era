package com.acme.shopbff.storefront.infrastructure.client;

import com.acme.shopbff.storefront.domain.exceptions.RequestRejectedException;
import java.util.Map;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestClient;

/** One call to a dependency, with its answer turned into the domain's errors. */
final class Http {

    private static final ParameterizedTypeReference<Map<String, Object>> BODY = new ParameterizedTypeReference<>() {
    };

    private Http() {
    }

    static <T> T call(String dependency, RestClient.RequestHeadersSpec<?> request, ParameterizedTypeReference<T> type) {
        try {
            return request.exchange((req, response) -> {
                int status = response.getStatusCode().value();
                if (status < 300) {
                    return response.bodyTo(type);
                }
                Map<String, Object> body = readBody(response);
                String error = body != null && body.get("error") != null ? String.valueOf(body.get("error"))
                        : dependency + " answered " + status;
                switch (status) {
                    case 404 -> throw new RequestRejectedException(RequestRejectedException.Reason.NOT_FOUND, error);
                    case 409 -> throw new RequestRejectedException(RequestRejectedException.Reason.CONFLICT, error);
                    case 402 -> throw new RequestRejectedException(
                            RequestRejectedException.Reason.PAYMENT_DECLINED, error);
                    case 400 -> throw new RequestRejectedException(RequestRejectedException.Reason.INVALID, error);
                    default -> throw Downstream.unavailable(dependency, body, "it answered " + status);
                }
            });
        } catch (ResourceAccessException e) {
            throw Downstream.unavailable(dependency, null, "it does not answer");
        }
    }

    private static Map<String, Object> readBody(RestClient.RequestHeadersSpec.ConvertibleClientHttpResponse response) {
        try {
            return response.bodyTo(BODY);
        } catch (RuntimeException e) {
            return null;
        }
    }
}
