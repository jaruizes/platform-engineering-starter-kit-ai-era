package com.acme.shipments;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.properties.ConfigurationPropertiesScan;

@SpringBootApplication
@ConfigurationPropertiesScan
public class ShipmentsApplication {

    public static void main(String[] args) {
        SpringApplication.run(ShipmentsApplication.class, args);
    }
}
