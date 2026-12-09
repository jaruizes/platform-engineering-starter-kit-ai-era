package com.acme.shoppayments.charges.domain.model;

import java.time.Instant;

/** The charge of an order to a card. Only the last four digits of the card are kept. */
public record Payment(String orderId, long amountCents, String cardLast4, PaymentStatus status, Instant at) {

    /** The demo's card rule: a card that ends in 0000 is declined, any other is approved. */
    public static Payment charge(String orderId, long amountCents, String cardNumber, Instant at) {
        if (orderId == null || orderId.isBlank()) {
            throw new IllegalArgumentException("A payment needs the order it pays");
        }
        if (amountCents <= 0) {
            throw new IllegalArgumentException("The amount must be positive");
        }
        String digits = cardNumber == null ? "" : cardNumber.replaceAll("[^0-9]", "");
        if (digits.length() < 12) {
            throw new IllegalArgumentException("That is not a card number");
        }
        String last4 = digits.substring(digits.length() - 4);
        PaymentStatus status = "0000".equals(last4) ? PaymentStatus.DECLINED : PaymentStatus.APPROVED;
        return new Payment(orderId, amountCents, last4, status, at);
    }

    public boolean approved() {
        return status == PaymentStatus.APPROVED;
    }
}
