package com.acme.orders;

import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.httpBasic;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import org.junit.Test;
import org.junit.runner.RunWith;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.test.context.junit4.SpringRunner;
import org.springframework.test.web.servlet.MockMvc;

@RunWith(SpringRunner.class)
@SpringBootTest
@AutoConfigureMockMvc
public class OrderControllerTest {

    @Autowired
    private MockMvc mvc;

    @Test
    public void placesAnOrderAndReadsItBack() throws Exception {
        mvc.perform(post("/orders").with(httpBasic("shop", "change-me"))
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"customerId\":\"c-42\",\"total\":19.90}"))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.status").value("CREATED"));

        mvc.perform(get("/orders").param("customerId", "c-42"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[0].total").value(19.90));
    }

    @Test
    public void rejectsAnOrderWithoutCustomer() throws Exception {
        mvc.perform(post("/orders").with(httpBasic("shop", "change-me"))
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"total\":5}"))
                .andExpect(status().isBadRequest());
    }

    @Test
    public void writingNeedsCredentials() throws Exception {
        mvc.perform(post("/orders").contentType(MediaType.APPLICATION_JSON).content("{}"))
                .andExpect(status().isUnauthorized());
    }
}
