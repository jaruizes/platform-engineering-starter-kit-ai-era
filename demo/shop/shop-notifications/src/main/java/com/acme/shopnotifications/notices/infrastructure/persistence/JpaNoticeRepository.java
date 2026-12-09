package com.acme.shopnotifications.notices.infrastructure.persistence;

import com.acme.shopnotifications.notices.domain.model.Notice;
import com.acme.shopnotifications.notices.domain.model.NoticeKind;
import com.acme.shopnotifications.notices.domain.ports.NoticeRepository;
import java.util.List;
import org.springframework.stereotype.Component;

@Component
class JpaNoticeRepository implements NoticeRepository {

    private final NoticeJpaRepository jpa;

    JpaNoticeRepository(NoticeJpaRepository jpa) {
        this.jpa = jpa;
    }

    @Override
    public boolean exists(String orderId, NoticeKind kind) {
        return jpa.existsByOrderIdAndKind(orderId, kind.name());
    }

    @Override
    public void save(Notice n) {
        jpa.save(new NoticeEntity(n.email(), n.orderId(), n.kind().name(), n.text(), n.at()));
    }

    @Override
    public List<Notice> findByEmail(String email) {
        return jpa.findByEmailOrderByCreatedAtDesc(email).stream()
                .map(e -> new Notice(e.getEmail(), e.getOrderId(), NoticeKind.valueOf(e.getKind()), e.getText(),
                        e.getCreatedAt()))
                .toList();
    }
}
