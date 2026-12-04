package com.acme.shopnotifications.notices.infrastructure.api.rest;

import com.acme.shopnotifications.notices.business.NoticeService;
import java.util.List;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
class NoticeController {

    private final NoticeService notices;

    NoticeController(NoticeService notices) {
        this.notices = notices;
    }

    @GetMapping("/api/notices")
    List<NoticeResponse> notices(@RequestParam String email) {
        return notices.noticesOf(email).stream()
                .map(n -> new NoticeResponse(n.orderId(), n.kind().name(), n.text(), n.at().toString()))
                .toList();
    }

    record NoticeResponse(String orderId, String kind, String text, String at) {
    }
}
