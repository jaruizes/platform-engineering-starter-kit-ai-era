package com.acme.shopshipments.delivery.domain.exceptions;

public class ShipmentNotFoundException extends RuntimeException {

    public ShipmentNotFoundException(String orderId) {
        super("Order " + orderId + " has not been shipped yet");
    }
}
