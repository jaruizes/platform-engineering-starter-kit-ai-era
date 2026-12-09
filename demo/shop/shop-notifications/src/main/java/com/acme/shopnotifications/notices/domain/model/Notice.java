package com.acme.shopnotifications.notices.domain.model;

import java.time.Instant;

/** A message to the customer about one of their orders (the demo keeps it instead of emailing it). */
public record Notice(String email, String orderId, NoticeKind kind, String text, Instant at) {

    public static Notice orderPaid(String email, String orderId, long totalCents, Instant at) {
        return new Notice(email, orderId, NoticeKind.ORDER_PAID, String.format(java.util.Locale.ENGLISH,
                "Hemos recibido el pago de tu pedido %s (%d,%02d €).", orderId, totalCents / 100, totalCents % 100), at);
    }

    public static Notice shipmentDispatched(String email, String orderId, String carrier, String code, Instant at) {
        return new Notice(email, orderId, NoticeKind.SHIPMENT_DISPATCHED,
                "Tu pedido " + orderId + " va de camino con " + carrier + ". Seguimiento: " + code + ".", at);
    }
}
