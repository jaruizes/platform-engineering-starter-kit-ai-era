package com.acme.shopbff.storefront.infrastructure.api.rest;

import com.acme.shopbff.storefront.business.StorefrontService;
import com.acme.shopbff.storefront.domain.model.CartLine;
import com.acme.shopbff.storefront.domain.model.Notice;
import com.acme.shopbff.storefront.domain.model.PlacedOrder;
import com.acme.shopbff.storefront.domain.model.Product;
import com.acme.shopbff.storefront.domain.model.Tracking;
import java.util.List;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

/** The API of the shop's web (shop-web calls it under /api). */
@RestController
class StorefrontController {

    private final StorefrontService storefront;

    StorefrontController(StorefrontService storefront) {
        this.storefront = storefront;
    }

    @GetMapping("/api/products")
    List<Product> products() {
        return storefront.products();
    }

    @PostMapping("/api/checkout")
    @ResponseStatus(HttpStatus.CREATED)
    PlacedOrder checkout(@RequestBody CheckoutRequest request) {
        return storefront.checkout(request.email(), request.cardNumber(), request.lines());
    }

    @GetMapping("/api/orders/{id}/tracking")
    Tracking tracking(@PathVariable String id) {
        return storefront.tracking(id);
    }

    @GetMapping("/api/notices")
    List<Notice> notices(@RequestParam String email) {
        return storefront.notices(email);
    }

    record CheckoutRequest(String email, String cardNumber, List<CartLine> lines) {
    }
}
