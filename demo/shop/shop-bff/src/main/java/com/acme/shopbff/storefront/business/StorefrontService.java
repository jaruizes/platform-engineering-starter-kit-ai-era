package com.acme.shopbff.storefront.business;

import com.acme.shopbff.storefront.domain.exceptions.DependencyUnavailableException;
import com.acme.shopbff.storefront.domain.model.CartLine;
import com.acme.shopbff.storefront.domain.model.Notice;
import com.acme.shopbff.storefront.domain.model.PlacedOrder;
import com.acme.shopbff.storefront.domain.model.Product;
import com.acme.shopbff.storefront.domain.model.Shipment;
import com.acme.shopbff.storefront.domain.model.Tracking;
import com.acme.shopbff.storefront.domain.ports.Catalog;
import com.acme.shopbff.storefront.domain.ports.Notices;
import com.acme.shopbff.storefront.domain.ports.Orders;
import com.acme.shopbff.storefront.domain.ports.Shipments;
import java.util.List;
import org.springframework.stereotype.Service;

/** What the shop's web needs, composed from the shop's services. */
@Service
public class StorefrontService {

    private final Catalog catalog;
    private final Orders orders;
    private final Shipments shipments;
    private final Notices notices;

    public StorefrontService(Catalog catalog, Orders orders, Shipments shipments, Notices notices) {
        this.catalog = catalog;
        this.orders = orders;
        this.shipments = shipments;
        this.notices = notices;
    }

    public List<Product> products() {
        return catalog.products();
    }

    public PlacedOrder checkout(String email, String cardNumber, List<CartLine> lines) {
        return orders.place(email, cardNumber, lines);
    }

    /** The order always comes from shop-orders; the shipment is shown when shop-shipments answers. */
    public Tracking tracking(String orderId) {
        PlacedOrder order = orders.order(orderId);
        try {
            Shipment shipment = shipments.of(orderId).orElse(null);
            return new Tracking(order, shipment, List.of());
        } catch (DependencyUnavailableException e) {
            return new Tracking(order, null, e.chain());
        }
    }

    public List<Notice> notices(String email) {
        return notices.of(email);
    }
}
