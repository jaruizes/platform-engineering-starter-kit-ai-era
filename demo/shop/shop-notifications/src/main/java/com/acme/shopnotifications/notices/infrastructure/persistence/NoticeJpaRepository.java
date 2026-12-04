package com.acme.shopnotifications.notices.infrastructure.persistence;

import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;

interface NoticeJpaRepository extends JpaRepository<NoticeEntity, Long> {

    boolean existsByOrderIdAndKind(String orderId, String kind);

    List<NoticeEntity> findByEmailOrderByCreatedAtDesc(String email);
}
