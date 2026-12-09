package com.acme.shopnotifications.notices.domain.ports;

import com.acme.shopnotifications.notices.domain.model.Notice;
import com.acme.shopnotifications.notices.domain.model.NoticeKind;
import java.util.List;

public interface NoticeRepository {

    boolean exists(String orderId, NoticeKind kind);

    void save(Notice notice);

    List<Notice> findByEmail(String email);
}
