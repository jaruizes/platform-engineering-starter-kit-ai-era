package com.acme.shopinventory.stock.infrastructure.api.rest;

import com.acme.shopinventory.stock.domain.exceptions.OutOfStockException;
import com.acme.shopinventory.stock.domain.exceptions.UnknownProductException;
import java.util.Map;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

@RestControllerAdvice
class ErrorHandler {

    @ExceptionHandler(OutOfStockException.class)
    ResponseEntity<Map<String, String>> outOfStock(OutOfStockException e) {
        return ResponseEntity.status(HttpStatus.CONFLICT).body(Map.of("error", e.getMessage(), "sku", e.sku()));
    }

    @ExceptionHandler(UnknownProductException.class)
    ResponseEntity<Map<String, String>> unknown(UnknownProductException e) {
        return ResponseEntity.status(HttpStatus.NOT_FOUND).body(Map.of("error", e.getMessage()));
    }

    @ExceptionHandler(IllegalArgumentException.class)
    ResponseEntity<Map<String, String>> invalid(IllegalArgumentException e) {
        return ResponseEntity.badRequest().body(Map.of("error", e.getMessage()));
    }

    /** The service's own database is down or does not answer: name it, so the caller knows. */
    @ExceptionHandler({org.springframework.dao.DataAccessException.class,
            org.springframework.transaction.TransactionException.class})
    ResponseEntity<Map<String, Object>> databaseDown(RuntimeException e) {
        return ResponseEntity.status(HttpStatus.SERVICE_UNAVAILABLE).body(Map.of(
                "error", "shop-inventory cannot reach its database",
                "dependency", "shop-inventory-db",
                "chain", java.util.List.of("shop-inventory-db")));
    }
}
