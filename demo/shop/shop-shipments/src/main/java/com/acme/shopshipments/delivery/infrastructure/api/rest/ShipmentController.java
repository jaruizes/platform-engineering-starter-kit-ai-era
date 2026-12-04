package com.acme.shopshipments.delivery.infrastructure.api.rest;

import com.acme.shopshipments.delivery.business.DispatchService;
import com.acme.shopshipments.delivery.domain.model.Shipment;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RestController;

@RestController
class ShipmentController {

    private final DispatchService dispatch;

    ShipmentController(DispatchService dispatch) {
        this.dispatch = dispatch;
    }

    @GetMapping("/api/shipments/{orderId}")
    ShipmentResponse shipment(@PathVariable String orderId) {
        Shipment s = dispatch.shipmentOf(orderId);
        return new ShipmentResponse(s.orderId(), "DISPATCHED", s.carrier(), s.trackingCode(),
                s.dispatchedAt().toString());
    }

    record ShipmentResponse(String orderId, String status, String carrier, String trackingCode,
            String dispatchedAt) {
    }
}
