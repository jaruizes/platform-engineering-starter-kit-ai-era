package com.acme.shopshipments.delivery.infrastructure.api.rest;

import com.acme.shopshipments.delivery.domain.exceptions.ShipmentNotFoundException;
import java.util.Map;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

@RestControllerAdvice
class ErrorHandler {

    @ExceptionHandler(ShipmentNotFoundException.class)
    ResponseEntity<Map<String, Object>> notFound(ShipmentNotFoundException e) {
        return ResponseEntity.status(HttpStatus.NOT_FOUND).body(Map.of("error", e.getMessage()));
    }

    /** The service's own database is down or does not answer: name it, so the caller knows. */
    @ExceptionHandler({org.springframework.dao.DataAccessException.class,
            org.springframework.transaction.TransactionException.class})
    ResponseEntity<Map<String, Object>> databaseDown(RuntimeException e) {
        return ResponseEntity.status(HttpStatus.SERVICE_UNAVAILABLE).body(Map.of(
                "error", "shop-shipments cannot reach its database",
                "dependency", "shop-shipments-db",
                "chain", java.util.List.of("shop-shipments-db")));
    }
}
