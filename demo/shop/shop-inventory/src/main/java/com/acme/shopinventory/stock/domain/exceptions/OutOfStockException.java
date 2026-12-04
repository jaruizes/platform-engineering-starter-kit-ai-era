package com.acme.shopinventory.stock.domain.exceptions;

public class OutOfStockException extends RuntimeException {

    private final String sku;

    public OutOfStockException(String sku, int wanted, int available) {
        super("Not enough stock of " + sku + ": wanted " + wanted + ", " + available + " left");
        this.sku = sku;
    }

    public String sku() {
        return sku;
    }
}
