package com.acme.shoporders.checkout.infrastructure.api.rest;

import com.acme.shoporders.checkout.domain.exceptions.DependencyUnavailableException;
import com.acme.shoporders.checkout.domain.exceptions.OrderNotFoundException;
import com.acme.shoporders.checkout.domain.exceptions.OrderRejectedException;
import java.util.Map;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

@RestControllerAdvice
class ErrorHandler {

    /** A dependency failed: 503 with the chain of failing pieces, root cause last. */
    @ExceptionHandler(DependencyUnavailableException.class)
    ResponseEntity<Map<String, Object>> unavailable(DependencyUnavailableException e) {
        return ResponseEntity.status(HttpStatus.SERVICE_UNAVAILABLE).body(Map.of(
                "error", "shop-orders cannot place orders: " + e.getMessage(),
                "dependency", e.dependency(),
                "chain", e.chain()));
    }

    @ExceptionHandler(OrderRejectedException.class)
    ResponseEntity<Map<String, Object>> rejected(OrderRejectedException e) {
        HttpStatus status = e.reason() == OrderRejectedException.Reason.PAYMENT_DECLINED
                ? HttpStatus.PAYMENT_REQUIRED : HttpStatus.CONFLICT;
        return ResponseEntity.status(status).body(Map.of("error", e.getMessage(), "reason", e.reason().name()));
    }

    @ExceptionHandler(OrderNotFoundException.class)
    ResponseEntity<Map<String, Object>> notFound(OrderNotFoundException e) {
        return ResponseEntity.status(HttpStatus.NOT_FOUND).body(Map.of("error", e.getMessage()));
    }

    @ExceptionHandler(IllegalArgumentException.class)
    ResponseEntity<Map<String, Object>> invalid(IllegalArgumentException e) {
        return ResponseEntity.badRequest().body(Map.of("error", e.getMessage()));
    }

    /** The service's own database is down or does not answer: name it, so the caller knows. */
    @ExceptionHandler({org.springframework.dao.DataAccessException.class,
            org.springframework.transaction.TransactionException.class})
    ResponseEntity<Map<String, Object>> databaseDown(RuntimeException e) {
        return ResponseEntity.status(HttpStatus.SERVICE_UNAVAILABLE).body(Map.of(
                "error", "shop-orders cannot reach its database",
                "dependency", "shop-orders-db",
                "chain", java.util.List.of("shop-orders-db")));
    }
}
