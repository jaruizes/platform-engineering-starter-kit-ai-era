package com.acme.shopbff;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.health.actuate.endpoint.HealthEndpoint;
import org.springframework.boot.test.context.SpringBootTest;

/** The service starts (it has no database: it composes the shop's services) and reports itself healthy. */
@SpringBootTest
class ApplicationIT {

    @Autowired
    private HealthEndpoint health;

    @Test
    void whenTheServiceStarts_thenItIsHealthy() {
        assertThat(health.health().getStatus().getCode()).isEqualTo("UP");
    }
}
