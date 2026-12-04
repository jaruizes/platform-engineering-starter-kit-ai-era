package com.acme.shoppayments.charges.infrastructure.persistence;

import com.acme.shoppayments.charges.domain.model.Payment;
import com.acme.shoppayments.charges.domain.model.PaymentStatus;
import com.acme.shoppayments.charges.domain.ports.PaymentRepository;
import java.util.Optional;
import org.springframework.stereotype.Component;

@Component
class JpaPaymentRepository implements PaymentRepository {

    private final PaymentJpaRepository jpa;

    JpaPaymentRepository(PaymentJpaRepository jpa) {
        this.jpa = jpa;
    }

    @Override
    public Optional<Payment> findByOrderId(String orderId) {
        return jpa.findById(orderId).map(e -> new Payment(e.getOrderId(), e.getAmountCents(), e.getCardLast4(),
                PaymentStatus.valueOf(e.getStatus()), e.getChargedAt()));
    }

    @Override
    public void save(Payment p) {
        jpa.save(new PaymentEntity(p.orderId(), p.amountCents(), p.cardLast4(), p.status().name(), p.at()));
    }
}
