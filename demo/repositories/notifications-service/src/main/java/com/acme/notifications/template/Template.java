package com.acme.notifications.template;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;

/** A message the business writes once and sends many times: ${name} is replaced when it is sent. */
public record Template(String id, @NotNull Channel channel, String subject, @NotBlank String body) {

    public enum Channel { EMAIL, SMS }

    public Template withId(String newId) {
        return new Template(newId, channel, subject, body);
    }
}
