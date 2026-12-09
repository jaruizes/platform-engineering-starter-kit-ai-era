package com.acme.shoppayments.charges.infrastructure.persistence;

import org.springframework.data.jpa.repository.JpaRepository;

interface PaymentJpaRepository extends JpaRepository<PaymentEntity, String> {
}
