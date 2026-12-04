package com.acme.shopshipments.delivery.infrastructure.persistence;

import java.time.Clock;
import java.util.List;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

/** The outbox as the relay sees it: the events not yet published, oldest first. */
@Component
public class OutboxStore {

    private final OutboxJpaRepository jpa;
    private final Clock clock;

    OutboxStore(OutboxJpaRepository jpa, Clock clock) {
        this.jpa = jpa;
        this.clock = clock;
    }

    void add(String topic, String key, String payload) {
        jpa.save(new OutboxEntity(topic, key, payload, clock.instant()));
    }

    @Transactional(readOnly = true)
    public List<Message> pending() {
        return jpa.findTop50ByPublishedAtIsNullOrderByIdAsc().stream()
                .map(e -> new Message(e.getId(), e.getTopic(), e.getKey(), e.getPayload()))
                .toList();
    }

    @Transactional(readOnly = true)
    public long backlog() {
        return jpa.countByPublishedAtIsNull();
    }

    @Transactional
    public void markPublished(long id) {
        jpa.findById(id).ifPresent(e -> e.published(clock.instant()));
    }

    public record Message(long id, String topic, String key, String payload) {
    }
}
