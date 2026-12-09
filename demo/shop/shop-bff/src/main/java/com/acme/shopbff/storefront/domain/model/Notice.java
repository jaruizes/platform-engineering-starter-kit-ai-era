package com.acme.shopbff.storefront.domain.model;

public record Notice(String orderId, String kind, String text, String at) {
}
