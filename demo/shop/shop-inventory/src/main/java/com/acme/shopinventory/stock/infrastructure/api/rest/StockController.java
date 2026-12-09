package com.acme.shopinventory.stock.infrastructure.api.rest;

import com.acme.shopinventory.stock.business.StockService;
import com.acme.shopinventory.stock.domain.model.StockLine;
import java.util.List;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@RestController
class StockController {

    private final StockService stock;

    StockController(StockService stock) {
        this.stock = stock;
    }

    @GetMapping("/api/products")
    List<ProductResponse> products() {
        return stock.products().stream()
                .map(p -> new ProductResponse(p.sku(), p.name(), p.priceCents(), p.available()))
                .toList();
    }

    @PostMapping("/api/reservations")
    @ResponseStatus(HttpStatus.CREATED)
    ReservationResponse reserve(@RequestBody ReservationRequest request) {
        List<StockLine> lines = request.lines() == null ? List.of()
                : request.lines().stream().map(l -> new StockLine(l.sku(), l.quantity())).toList();
        return new ReservationResponse(request.orderId(), stock.reserve(request.orderId(), lines).stream()
                .map(l -> new ReservationResponse.Line(l.sku(), l.name(), l.quantity(), l.unitPriceCents()))
                .toList());
    }

    record ProductResponse(String sku, String name, long priceCents, int available) {
    }

    record ReservationRequest(String orderId, List<Line> lines) {
        record Line(String sku, int quantity) {
        }
    }

    record ReservationResponse(String orderId, List<Line> lines) {
        record Line(String sku, String name, int quantity, long unitPriceCents) {
        }
    }
}
