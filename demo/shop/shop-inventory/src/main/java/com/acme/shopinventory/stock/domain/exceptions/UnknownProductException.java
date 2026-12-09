package com.acme.shopinventory.stock.domain.exceptions;

public class UnknownProductException extends RuntimeException {

    public UnknownProductException(String sku) {
        super("There is no product " + sku);
    }
}
