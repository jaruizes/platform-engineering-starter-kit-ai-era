package com.acme.shoppayments.charges.business;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.acme.shoppayments.charges.domain.exceptions.PaymentNotFoundException;
import com.acme.shoppayments.charges.domain.model.Payment;
import com.acme.shoppayments.charges.domain.model.PaymentStatus;
import com.acme.shoppayments.charges.domain.ports.PaymentRepository;
import java.time.Clock;
import java.time.Instant;
import java.time.ZoneOffset;
import java.util.HashMap;
import java.util.Map;
import java.util.Optional;
import org.junit.jupiter.api.Test;

class ChargeServiceTest {

    private final Map<String, Payment> stored = new HashMap<>();
    private final PaymentRepository repository = new PaymentRepository() {
        @Override
        public Optional<Payment> findByOrderId(String orderId) {
            return Optional.ofNullable(stored.get(orderId));
        }

        @Override
        public void save(Payment payment) {
            stored.put(payment.orderId(), payment);
        }
    };
    private final ChargeService charges = new ChargeService(repository,
            Clock.fixed(Instant.parse("2026-12-01T10:00:00Z"), ZoneOffset.UTC));

    @Test
    void givenAGoodCard_whenAnOrderIsCharged_thenItIsApprovedAndOnlyTheLastDigitsAreKept() {
        Payment payment = charges.charge("o-1", 2490, "4242 4242 4242 4242");

        assertThat(payment.status()).isEqualTo(PaymentStatus.APPROVED);
        assertThat(payment.cardLast4()).isEqualTo("4242");
        assertThat(charges.of("o-1")).isEqualTo(payment);
    }

    @Test
    void givenACardEndingIn0000_whenAnOrderIsCharged_thenItIsDeclined() {
        assertThat(charges.charge("o-2", 1290, "4000000000000000").status()).isEqualTo(PaymentStatus.DECLINED);
    }

    @Test
    void givenAnOrderAlreadyCharged_whenItIsChargedAgain_thenTheFirstAnswerIsKept() {
        Payment first = charges.charge("o-3", 1290, "4242424242424242");

        assertThat(charges.charge("o-3", 9999, "4000000000000000")).isEqualTo(first);
    }

    @Test
    void invalidChargesAreRefused() {
        assertThatThrownBy(() -> charges.charge("o-4", 0, "4242424242424242"))
                .isInstanceOf(IllegalArgumentException.class);
        assertThatThrownBy(() -> charges.charge("o-5", 100, "123")).isInstanceOf(IllegalArgumentException.class);
        assertThatThrownBy(() -> charges.charge(" ", 100, "4242424242424242"))
                .isInstanceOf(IllegalArgumentException.class);
        assertThatThrownBy(() -> charges.of("nope")).isInstanceOf(PaymentNotFoundException.class);
    }
}
