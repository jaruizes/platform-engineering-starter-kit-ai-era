package com.acme.shoppayments.charges.business;

import com.acme.shoppayments.charges.domain.exceptions.PaymentNotFoundException;
import com.acme.shoppayments.charges.domain.model.Payment;
import com.acme.shoppayments.charges.domain.ports.PaymentRepository;
import java.time.Clock;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/** Charges an order once: asking again for the same order returns the first answer. */
@Service
public class ChargeService {

    private final PaymentRepository payments;
    private final Clock clock;

    public ChargeService(PaymentRepository payments, Clock clock) {
        this.payments = payments;
        this.clock = clock;
    }

    @Transactional
    public Payment charge(String orderId, long amountCents, String cardNumber) {
        return payments.findByOrderId(orderId).orElseGet(() -> {
            Payment payment = Payment.charge(orderId, amountCents, cardNumber, clock.instant());
            payments.save(payment);
            return payment;
        });
    }

    @Transactional(readOnly = true)
    public Payment of(String orderId) {
        return payments.findByOrderId(orderId).orElseThrow(() -> new PaymentNotFoundException(orderId));
    }
}
