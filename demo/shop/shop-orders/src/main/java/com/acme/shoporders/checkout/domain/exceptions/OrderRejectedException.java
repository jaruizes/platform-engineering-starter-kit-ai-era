package com.acme.shoporders.checkout.domain.exceptions;

/** The order cannot be placed for a business reason (no stock, card declined). */
public class OrderRejectedException extends RuntimeException {

    public enum Reason { OUT_OF_STOCK, PAYMENT_DECLINED }

    private final Reason reason;

    public OrderRejectedException(Reason reason, String message) {
        super(message);
        this.reason = reason;
    }

    public Reason reason() {
        return reason;
    }
}
