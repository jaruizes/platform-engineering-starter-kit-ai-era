package com.acme.shipments;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.verify;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.patch;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.MvcResult;

import com.fasterxml.jackson.databind.ObjectMapper;

@SpringBootTest(properties = "spring.kafka.listener.auto-startup=false")
@AutoConfigureMockMvc
class ShipmentControllerTest {

    private static final String SHIPMENT = """
            {"orderId": "o-1001", "customerId": "c-42", "carrier": "SEUR",
             "address": {"name": "Ana", "street": "Gran Vía 1", "city": "Madrid", "postalCode": "28013", "country": "ES"}}
            """;

    @Autowired
    MockMvc mvc;

    @Autowired
    ObjectMapper json;

    @MockitoBean
    KafkaTemplate<String, Object> kafka;

    @Test
    void createsAShipmentFollowsItAndTellsOtherSystems() throws Exception {
        MvcResult created = mvc.perform(post("/api/v1/shipments").contentType(MediaType.APPLICATION_JSON).content(SHIPMENT))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.status").value("PENDING"))
                .andReturn();
        String id = json.readTree(created.getResponse().getContentAsString()).get("id").asText();
        verify(kafka).send(eq("shipments.shipment-created.v1"), eq("o-1001"), any());

        mvc.perform(patch("/api/v1/shipments/{id}/status", id).contentType(MediaType.APPLICATION_JSON)
                        .content("{\"status\": \"PICKED_UP\"}"))
                .andExpect(status().isOk());
        verify(kafka).send(eq("shipments.shipment-status-changed.v1"), eq("o-1001"), any());

        mvc.perform(patch("/api/v1/shipments/{id}/status", id).contentType(MediaType.APPLICATION_JSON)
                        .content("{\"status\": \"DELIVERED\"}"))
                .andExpect(status().isConflict())
                .andExpect(jsonPath("$.detail").value("A shipment PICKED_UP cannot become DELIVERED."));

        mvc.perform(get("/api/v1/shipments").param("orderId", "o-1001"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[0].trackingCode").exists());
    }

    @Test
    void unknownShipmentsAndInvalidRequests() throws Exception {
        mvc.perform(get("/api/v1/shipments/{id}", "7f1b2a52-1111-4c2a-9a55-000000000000"))
                .andExpect(status().isNotFound());
        mvc.perform(post("/api/v1/shipments").contentType(MediaType.APPLICATION_JSON).content("{\"orderId\": \"\"}"))
                .andExpect(status().isBadRequest());
    }
}
