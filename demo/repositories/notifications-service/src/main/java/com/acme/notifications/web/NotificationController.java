package com.acme.notifications.web;

import java.util.List;
import java.util.Map;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import com.acme.notifications.template.Renderer;
import com.acme.notifications.template.Template;
import com.acme.notifications.template.TemplateNotFoundException;
import com.acme.notifications.template.TemplateRepository;

@RestController
@RequestMapping("/api/v1")
public class NotificationController {

    private final TemplateRepository templates;
    private final Renderer renderer;

    NotificationController(TemplateRepository templates, Renderer renderer) {
        this.templates = templates;
        this.renderer = renderer;
    }

    @GetMapping("/templates")
    List<Template> templates() {
        return templates.all();
    }

    @PutMapping("/templates/{id}")
    Template save(@PathVariable String id, @Valid @RequestBody Template template) {
        return templates.save(template.withId(id));
    }

    /** What a customer would receive: the template filled with these values. */
    @PostMapping("/notifications/preview")
    Renderer.Rendered preview(@Valid @RequestBody Preview request) {
        Template template = templates.find(request.templateId())
                .orElseThrow(() -> new TemplateNotFoundException(request.templateId()));
        return renderer.render(template, request.values() == null ? Map.of() : request.values());
    }

    record Preview(@NotBlank String templateId, Map<String, String> values) {
    }
}
