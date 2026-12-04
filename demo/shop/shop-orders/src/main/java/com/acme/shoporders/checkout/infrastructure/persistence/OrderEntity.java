package com.acme.shoporders.checkout.infrastructure.persistence;

import jakarta.persistence.CollectionTable;
import jakarta.persistence.Column;
import jakarta.persistence.ElementCollection;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.OrderColumn;
import jakarta.persistence.Table;
import java.time.Instant;
import java.util.ArrayList;
import java.util.List;

@Entity
@Table(name = "orders")
public class OrderEntity {

    @Id
    private String id;

    @Column(nullable = false)
    private String email;

    @Column(nullable = false)
    private String status;

    @Column(name = "placed_at", nullable = false)
    private Instant placedAt;

    @ElementCollection(fetch = FetchType.EAGER)
    @CollectionTable(name = "order_line", joinColumns = @JoinColumn(name = "order_id"))
    @OrderColumn(name = "position")
    private List<OrderLineEmbeddable> lines = new ArrayList<>();

    protected OrderEntity() {
    }

    OrderEntity(String id, String email, String status, Instant placedAt, List<OrderLineEmbeddable> lines) {
        this.id = id;
        this.email = email;
        this.status = status;
        this.placedAt = placedAt;
        this.lines = new ArrayList<>(lines);
    }

    String getId() {
        return id;
    }

    String getEmail() {
        return email;
    }

    String getStatus() {
        return status;
    }

    Instant getPlacedAt() {
        return placedAt;
    }

    List<OrderLineEmbeddable> getLines() {
        return lines;
    }
}
