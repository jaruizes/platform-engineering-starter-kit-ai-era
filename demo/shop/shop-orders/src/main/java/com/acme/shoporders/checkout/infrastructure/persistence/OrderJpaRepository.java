package com.acme.shoporders.checkout.infrastructure.persistence;

import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;

interface OrderJpaRepository extends JpaRepository<OrderEntity, String> {

    List<OrderEntity> findByEmailOrderByPlacedAtDesc(String email);
}
