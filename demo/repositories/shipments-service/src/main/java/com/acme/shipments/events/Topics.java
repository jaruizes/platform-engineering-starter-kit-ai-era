package com.acme.shipments.events;

import org.springframework.boot.context.properties.ConfigurationProperties;

/** The Kafka topics of the service, from application.yml (shipments.topics). */
@ConfigurationProperties("shipments.topics")
public record Topics(String shipmentCreated, String shipmentStatusChanged, String orderPaid) {}
