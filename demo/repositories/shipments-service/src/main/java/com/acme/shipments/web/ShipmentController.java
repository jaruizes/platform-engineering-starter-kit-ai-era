package com.acme.shipments.web;

import java.util.List;
import java.util.UUID;

import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import com.acme.shipments.shipment.Shipment;
import com.acme.shipments.shipment.ShipmentNotFoundException;
import com.acme.shipments.shipment.ShipmentService;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;

@RestController
@RequestMapping("/api/v1/shipments")
public class ShipmentController {

    public record CreateShipment(@NotBlank String orderId, @NotBlank String customerId,
                                 @NotNull @Valid AddressRequest address, Shipment.Carrier carrier) {}

    public record AddressRequest(@NotBlank String name, @NotBlank String street, @NotBlank String city,
                                 @NotBlank String postalCode, @NotBlank String country) {
        Shipment.Address toAddress() {
            return new Shipment.Address(name, street, city, postalCode, country);
        }
    }

    public record ChangeStatus(@NotNull Shipment.Status status) {}

    private final ShipmentService shipments;

    public ShipmentController(ShipmentService shipments) {
        this.shipments = shipments;
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public Shipment create(@Valid @RequestBody CreateShipment request) {
        Shipment.Carrier carrier = request.carrier() == null ? Shipment.Carrier.CORREOS_EXPRESS : request.carrier();
        return shipments.create(request.orderId(), request.customerId(), request.address().toAddress(), carrier);
    }

    @GetMapping("/{id}")
    public Shipment get(@PathVariable UUID id) {
        return shipments.find(id).orElseThrow(() -> new ShipmentNotFoundException(id));
    }

    @GetMapping
    public List<Shipment> list(@RequestParam(required = false) String orderId) {
        return shipments.findByOrder(orderId);
    }

    @PatchMapping("/{id}/status")
    public Shipment changeStatus(@PathVariable UUID id, @Valid @RequestBody ChangeStatus request) {
        return shipments.changeStatus(id, request.status());
    }
}
