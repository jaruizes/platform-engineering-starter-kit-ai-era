package com.acme.shoppayments.charges.domain.exceptions;

public class PaymentNotFoundException extends RuntimeException {

    public PaymentNotFoundException(String orderId) {
        super("There is no payment for order " + orderId);
    }
}
