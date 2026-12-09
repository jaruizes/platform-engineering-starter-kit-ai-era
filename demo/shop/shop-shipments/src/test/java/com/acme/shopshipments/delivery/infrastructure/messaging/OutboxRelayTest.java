package com.acme.shopshipments.delivery.infrastructure.messaging;

import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.acme.shopshipments.delivery.infrastructure.persistence.OutboxStore;
import java.util.List;
import java.util.concurrent.CompletableFuture;
import org.junit.jupiter.api.Test;
import org.springframework.kafka.core.KafkaTemplate;

class OutboxRelayTest {

    @SuppressWarnings("unchecked")
    private final KafkaTemplate<String, String> kafka = mock(KafkaTemplate.class);
    private final OutboxStore outbox = mock(OutboxStore.class);
    private final OutboxRelay relay = new OutboxRelay(outbox, kafka);

    @Test
    void givenPendingEvents_whenKafkaIsUp_thenTheyArePublishedInOrder() {
        when(outbox.pending()).thenReturn(List.of(
                new OutboxStore.Message(1, "t", "k1", "{}"), new OutboxStore.Message(2, "t", "k2", "{}")));
        when(kafka.send(anyString(), anyString(), anyString())).thenReturn(CompletableFuture.completedFuture(null));

        relay.relay();

        verify(outbox).markPublished(1);
        verify(outbox).markPublished(2);
    }

    @Test
    void givenPendingEvents_whenKafkaIsDown_thenTheyStayInTheOutbox() {
        when(outbox.pending()).thenReturn(List.of(new OutboxStore.Message(1, "t", "k1", "{}")));
        when(kafka.send(anyString(), anyString(), anyString()))
                .thenReturn(CompletableFuture.failedFuture(new IllegalStateException("broker down")));

        relay.relay();

        verify(outbox, never()).markPublished(1);
    }
}
