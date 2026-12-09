package com.acme.shoporders.checkout.domain.exceptions;

import java.util.List;

/** A piece this service needs did not answer. The chain names it and what failed below it. */
public class DependencyUnavailableException extends RuntimeException {

    private final String dependency;
    private final List<String> chain;

    public DependencyUnavailableException(String dependency, List<String> chain, String reason) {
        super(dependency + " is not available: " + reason);
        this.dependency = dependency;
        this.chain = List.copyOf(chain);
    }

    public String dependency() {
        return dependency;
    }

    public List<String> chain() {
        return chain;
    }
}
