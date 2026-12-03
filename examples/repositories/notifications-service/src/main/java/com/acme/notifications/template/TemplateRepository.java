package com.acme.notifications.template;

import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.ConcurrentHashMap;

import org.springframework.stereotype.Repository;

import com.google.common.collect.ImmutableList;

/** The templates, in memory: the marketing team edits them through the API. */
@Repository
public class TemplateRepository {

    private final Map<String, Template> templates = new ConcurrentHashMap<>(Map.of(
            "order-paid", new Template("order-paid", Template.Channel.EMAIL,
                    "Your order ${orderId} is paid",
                    "Hello ${customerName}, we received the payment of order ${orderId} on ${date:yyyy-MM-dd}."),
            "shipment-picked-up", new Template("shipment-picked-up", Template.Channel.SMS, null,
                    "${carrier} picked up your order ${orderId}. Follow it at ${trackingUrl}")));

    public List<Template> all() {
        return ImmutableList.sortedCopyOf((a, b) -> a.id().compareTo(b.id()), templates.values());
    }

    public Optional<Template> find(String id) {
        return Optional.ofNullable(templates.get(id));
    }

    public Template save(Template template) {
        templates.put(template.id(), template);
        return template;
    }
}
