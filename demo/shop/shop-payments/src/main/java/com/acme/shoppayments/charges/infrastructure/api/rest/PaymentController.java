package com.acme.shoppayments.charges.infrastructure.api.rest;

import com.acme.shoppayments.charges.business.ChargeService;
import com.acme.shoppayments.charges.domain.model.Payment;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

@RestController
class PaymentController {

    private final ChargeService charges;

    PaymentController(ChargeService charges) {
        this.charges = charges;
    }

    /** 201 when the card is charged, 402 when it is declined. */
    @PostMapping("/api/payments")
    ResponseEntity<PaymentResponse> charge(@RequestBody ChargeRequest request) {
        Payment payment = charges.charge(request.orderId(), request.amountCents(), request.cardNumber());
        return ResponseEntity.status(payment.approved() ? HttpStatus.CREATED : HttpStatus.PAYMENT_REQUIRED)
                .body(PaymentResponse.of(payment));
    }

    @GetMapping("/api/payments/{orderId}")
    PaymentResponse payment(@PathVariable String orderId) {
        return PaymentResponse.of(charges.of(orderId));
    }

    record ChargeRequest(String orderId, long amountCents, String cardNumber) {
    }

    record PaymentResponse(String orderId, long amountCents, String cardLast4, String status) {
        static PaymentResponse of(Payment p) {
            return new PaymentResponse(p.orderId(), p.amountCents(), p.cardLast4(), p.status().name());
        }
    }
}
