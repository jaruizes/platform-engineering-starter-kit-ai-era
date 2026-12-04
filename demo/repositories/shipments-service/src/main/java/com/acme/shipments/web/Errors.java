package com.acme.shipments.web;

import org.springframework.http.HttpStatus;
import org.springframework.http.ProblemDetail;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

import com.acme.shipments.shipment.ShipmentConflictException;
import com.acme.shipments.shipment.ShipmentNotFoundException;

/** Errors as RFC 9457 problem details. Validation errors are Spring's own (400). */
@RestControllerAdvice
public class Errors {

    @ExceptionHandler(ShipmentNotFoundException.class)
    ProblemDetail notFound(ShipmentNotFoundException e) {
        return ProblemDetail.forStatusAndDetail(HttpStatus.NOT_FOUND, e.getMessage());
    }

    @ExceptionHandler(ShipmentConflictException.class)
    ProblemDetail conflict(ShipmentConflictException e) {
        return ProblemDetail.forStatusAndDetail(HttpStatus.CONFLICT, e.getMessage());
    }
}
