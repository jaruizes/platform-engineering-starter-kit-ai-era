package com.acme.notifications;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.put;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import java.time.LocalDate;

import org.hamcrest.Matchers;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;

@SpringBootTest
@AutoConfigureMockMvc
class NotificationControllerTest {

    @Autowired
    MockMvc mvc;

    @Test
    void fillsATemplateWithTheValuesAndTheDate() throws Exception {
        mvc.perform(post("/api/v1/notifications/preview").contentType(MediaType.APPLICATION_JSON)
                        .content("{\"templateId\": \"order-paid\", \"values\": {\"customerName\": \"Ana\", \"orderId\": \"o-1001\"}}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.channel").value("EMAIL"))
                .andExpect(jsonPath("$.subject").value("Your order o-1001 is paid"))
                .andExpect(jsonPath("$.body").value(Matchers.endsWith("of order o-1001 on " + LocalDate.now() + ".")));
    }

    @Test
    void theBusinessChangesATemplate() throws Exception {
        mvc.perform(put("/api/v1/templates/welcome").contentType(MediaType.APPLICATION_JSON)
                        .content("{\"channel\": \"SMS\", \"body\": \"Welcome, ${customerName}!\"}"))
                .andExpect(status().isOk());
        mvc.perform(get("/api/v1/templates"))
                .andExpect(jsonPath("$[*].id", Matchers.hasItem("welcome")));
        mvc.perform(post("/api/v1/notifications/preview").contentType(MediaType.APPLICATION_JSON)
                        .content("{\"templateId\": \"missing\"}"))
                .andExpect(status().isNotFound());
    }
}
