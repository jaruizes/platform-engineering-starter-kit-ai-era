package com.acme.notifications.template;

import java.util.Map;

import org.apache.commons.text.StringSubstitutor;
import org.apache.commons.text.lookup.StringLookupFactory;
import org.springframework.stereotype.Component;

import com.google.common.base.Strings;

/**
 * Fills a template: ${name} takes the value given for the message, and the
 * standard lookups give the rest, such as ${date:yyyy-MM-dd}.
 */
@Component
public class Renderer {

    public Rendered render(Template template, Map<String, String> values) {
        StringSubstitutor substitutor = new StringSubstitutor(
                StringLookupFactory.INSTANCE.interpolatorStringLookup(values));
        String subject = Strings.isNullOrEmpty(template.subject()) ? null : substitutor.replace(template.subject());
        return new Rendered(template.channel(), subject, substitutor.replace(template.body()));
    }

    public record Rendered(Template.Channel channel, String subject, String body) {
    }
}
