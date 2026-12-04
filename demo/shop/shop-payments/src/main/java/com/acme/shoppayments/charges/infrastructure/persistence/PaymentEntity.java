package com.acme.shoppayments.charges.infrastructure.persistence;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import java.time.Instant;

@Entity
@Table(name = "payment")
public class PaymentEntity {

    @Id
    @Column(name = "order_id")
    private String orderId;

    @Column(name = "amount_cents", nullable = false)
    private long amountCents;

    @Column(name = "card_last4", nullable = false)
    private String cardLast4;

    @Column(nullable = false)
    private String status;

    @Column(name = "charged_at", nullable = false)
    private Instant chargedAt;

    protected PaymentEntity() {
    }

    PaymentEntity(String orderId, long amountCents, String cardLast4, String status, Instant chargedAt) {
        this.orderId = orderId;
        this.amountCents = amountCents;
        this.cardLast4 = cardLast4;
        this.status = status;
        this.chargedAt = chargedAt;
    }

    String getOrderId() {
        return orderId;
    }

    long getAmountCents() {
        return amountCents;
    }

    String getCardLast4() {
        return cardLast4;
    }

    String getStatus() {
        return status;
    }

    Instant getChargedAt() {
        return chargedAt;
    }
}
