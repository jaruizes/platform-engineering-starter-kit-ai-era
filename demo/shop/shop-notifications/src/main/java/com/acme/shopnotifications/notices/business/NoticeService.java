package com.acme.shopnotifications.notices.business;

import com.acme.shopnotifications.notices.domain.model.Notice;
import com.acme.shopnotifications.notices.domain.ports.NoticeRepository;
import java.time.Clock;
import java.util.List;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/** Tells the customer about their orders, once per order and event (events can arrive twice). */
@Service
public class NoticeService {

    private final NoticeRepository notices;
    private final Clock clock;

    public NoticeService(NoticeRepository notices, Clock clock) {
        this.notices = notices;
        this.clock = clock;
    }

    @Transactional
    public void orderPaid(String email, String orderId, long totalCents) {
        record(Notice.orderPaid(email, orderId, totalCents, clock.instant()));
    }

    @Transactional
    public void shipmentDispatched(String email, String orderId, String carrier, String trackingCode) {
        record(Notice.shipmentDispatched(email, orderId, carrier, trackingCode, clock.instant()));
    }

    @Transactional(readOnly = true)
    public List<Notice> noticesOf(String email) {
        return notices.findByEmail(email);
    }

    private void record(Notice notice) {
        if (notice.email() == null || notice.email().isBlank()) {
            throw new IllegalArgumentException("A notice needs the customer's email");
        }
        if (!notices.exists(notice.orderId(), notice.kind())) {
            notices.save(notice);
        }
    }
}
