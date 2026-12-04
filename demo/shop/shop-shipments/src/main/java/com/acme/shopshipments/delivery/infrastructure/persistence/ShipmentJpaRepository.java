package com.acme.shopshipments.delivery.infrastructure.persistence;

import org.springframework.data.jpa.repository.JpaRepository;

interface ShipmentJpaRepository extends JpaRepository<ShipmentEntity, String> {
}
