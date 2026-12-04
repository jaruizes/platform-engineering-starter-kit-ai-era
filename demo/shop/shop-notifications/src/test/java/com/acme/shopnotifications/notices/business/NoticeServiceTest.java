package com.acme.shopnotifications.notices.business;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.acme.shopnotifications.notices.domain.model.Notice;
import com.acme.shopnotifications.notices.domain.model.NoticeKind;
import com.acme.shopnotifications.notices.domain.ports.NoticeRepository;
import java.time.Clock;
import java.time.Instant;
import java.time.ZoneOffset;
import java.util.ArrayList;
import java.util.List;
import org.junit.jupiter.api.Test;

class NoticeServiceTest {

    private final List<Notice> stored = new ArrayList<>();
    private final NoticeService notices = new NoticeService(new NoticeRepository() {
        @Override
        public boolean exists(String orderId, NoticeKind kind) {
            return stored.stream().anyMatch(n -> n.orderId().equals(orderId) && n.kind() == kind);
        }

        @Override
        public void save(Notice notice) {
            stored.add(notice);
        }

        @Override
        public List<Notice> findByEmail(String email) {
            return stored.stream().filter(n -> n.email().equals(email)).toList();
        }
    }, Clock.fixed(Instant.parse("2026-12-01T10:00:00Z"), ZoneOffset.UTC));

    @Test
    void givenAPaidAndShippedOrder_thenTheCustomerHasTwoNotices() {
        notices.orderPaid("ana@example.com", "ORD-1", 2580);
        notices.shipmentDispatched("ana@example.com", "ORD-1", "Mensajería Express", "TRK-1");

        assertThat(notices.noticesOf("ana@example.com")).extracting(Notice::text).containsExactly(
                "Hemos recibido el pago de tu pedido ORD-1 (25,80 €).",
                "Tu pedido ORD-1 va de camino con Mensajería Express. Seguimiento: TRK-1.");
    }

    @Test
    void givenTheSameEventTwice_thenThereIsOneNotice() {
        notices.orderPaid("ana@example.com", "ORD-2", 100);
        notices.orderPaid("ana@example.com", "ORD-2", 100);

        assertThat(notices.noticesOf("ana@example.com")).hasSize(1);
    }

    @Test
    void aNoticeNeedsAnEmail() {
        assertThatThrownBy(() -> notices.orderPaid("", "ORD-3", 100)).isInstanceOf(IllegalArgumentException.class);
    }
}
