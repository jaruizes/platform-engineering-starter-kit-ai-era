package com.acme.notifications.template;

public class TemplateNotFoundException extends RuntimeException {

    public TemplateNotFoundException(String id) {
        super("There is no template " + id + ".");
    }
}
