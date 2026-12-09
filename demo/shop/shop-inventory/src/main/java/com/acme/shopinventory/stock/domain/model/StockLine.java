package com.acme.shopinventory.stock.domain.model;

/** Units of a product an order wants. */
public record StockLine(String sku, int quantity) {
}
