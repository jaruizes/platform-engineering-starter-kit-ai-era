package com.acme.shopnotifications.notices.infrastructure.persistence;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import java.time.Instant;

@Entity
@Table(name = "notice")
public class NoticeEntity {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false)
    private String email;

    @Column(name = "order_id", nullable = false)
    private String orderId;

    @Column(nullable = false)
    private String kind;

    @Column(nullable = false)
    private String text;

    @Column(name = "created_at", nullable = false)
    private Instant createdAt;

    protected NoticeEntity() {
    }

    NoticeEntity(String email, String orderId, String kind, String text, Instant createdAt) {
        this.email = email;
        this.orderId = orderId;
        this.kind = kind;
        this.text = text;
        this.createdAt = createdAt;
    }

    String getEmail() {
        return email;
    }

    String getOrderId() {
        return orderId;
    }

    String getKind() {
        return kind;
    }

    String getText() {
        return text;
    }

    Instant getCreatedAt() {
        return createdAt;
    }
}
