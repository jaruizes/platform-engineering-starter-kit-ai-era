package com.acme.shopbff.storefront.domain.exceptions;

/** A dependency refused the request for a business reason; the customer can fix it. */
public class RequestRejectedException extends RuntimeException {

    public enum Reason { NOT_FOUND, CONFLICT, PAYMENT_DECLINED, INVALID }

    private final Reason reason;

    public RequestRejectedException(Reason reason, String message) {
        super(message);
        this.reason = reason;
    }

    public Reason reason() {
        return reason;
    }
}
