package com.acme.shoporders.checkout.domain.exceptions;

public class OrderNotFoundException extends RuntimeException {

    public OrderNotFoundException(String id) {
        super("There is no order " + id);
    }
}
