package com.acme.shoporders.checkout.domain.ports;

/** shop-payments: charges an order to a card. True when the charge is approved. */
public interface Payments {

    boolean charge(String orderId, long amountCents, String cardNumber);
}
