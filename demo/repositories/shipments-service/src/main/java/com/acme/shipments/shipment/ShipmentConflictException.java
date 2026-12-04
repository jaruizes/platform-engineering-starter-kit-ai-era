package com.acme.shipments.shipment;

public class ShipmentConflictException extends RuntimeException {

    public ShipmentConflictException(String message) {
        super(message);
    }
}
