package com.acme.shopbff.storefront.infrastructure.api.rest;

import com.acme.shopbff.storefront.domain.exceptions.DependencyUnavailableException;
import com.acme.shopbff.storefront.domain.exceptions.RequestRejectedException;
import java.util.Map;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

@RestControllerAdvice
class ErrorHandler {

    /**
     * A piece behind the BFF failed: 503 with the chain, from the service the
     * BFF called down to the root cause. The web shows it; the platform's
     * diagnosis (platformctl diagnose) confirms it with the live state.
     */
    @ExceptionHandler(DependencyUnavailableException.class)
    ResponseEntity<Map<String, Object>> unavailable(DependencyUnavailableException e) {
        return ResponseEntity.status(HttpStatus.SERVICE_UNAVAILABLE).body(Map.of(
                "error", e.getMessage(),
                "dependency", e.dependency(),
                "chain", e.chain()));
    }

    @ExceptionHandler(RequestRejectedException.class)
    ResponseEntity<Map<String, Object>> rejected(RequestRejectedException e) {
        HttpStatus status = switch (e.reason()) {
            case NOT_FOUND -> HttpStatus.NOT_FOUND;
            case CONFLICT -> HttpStatus.CONFLICT;
            case PAYMENT_DECLINED -> HttpStatus.PAYMENT_REQUIRED;
            case INVALID -> HttpStatus.BAD_REQUEST;
        };
        return ResponseEntity.status(status).body(Map.of("error", e.getMessage(), "reason", e.reason().name()));
    }
}
