package com.acme.shopshipments.delivery.infrastructure.messaging;

import com.acme.shopshipments.delivery.infrastructure.persistence.OutboxStore;
import java.util.concurrent.TimeUnit;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

/**
 * Publishes the outbox to Kafka, in order. When the broker is down the events
 * stay in the outbox and go out when it is back: the service keeps working.
 */
@Component
class OutboxRelay {

    private static final Logger LOG = LoggerFactory.getLogger(OutboxRelay.class);

    private final OutboxStore outbox;
    private final KafkaTemplate<String, String> kafka;

    OutboxRelay(OutboxStore outbox, KafkaTemplate<String, String> kafka) {
        this.outbox = outbox;
        this.kafka = kafka;
    }

    @Scheduled(fixedDelayString = "${shop.outbox.relay-every:2000}")
    void relay() {
        int published = 0;
        for (OutboxStore.Message message : outbox.pending()) {
            try {
                kafka.send(message.topic(), message.key(), message.payload()).get(10, TimeUnit.SECONDS);
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                return;
            } catch (Exception e) {
                LOG.warn("Kafka is not available; {} events wait in the outbox", outbox.backlog());
                return;
            }
            outbox.markPublished(message.id());
            published++;
        }
        if (published > 0) {
            LOG.info("Published {} events from the outbox", published);
        }
    }
}
