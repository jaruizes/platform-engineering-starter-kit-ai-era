package com.acme.shoppayments.charges.domain.ports;

import com.acme.shoppayments.charges.domain.model.Payment;
import java.util.Optional;

public interface PaymentRepository {

    Optional<Payment> findByOrderId(String orderId);

    void save(Payment payment);
}
