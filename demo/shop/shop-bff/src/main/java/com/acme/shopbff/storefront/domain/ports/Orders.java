package com.acme.shopbff.storefront.domain.ports;

import com.acme.shopbff.storefront.domain.model.CartLine;
import com.acme.shopbff.storefront.domain.model.PlacedOrder;
import java.util.List;

/** shop-orders. */
public interface Orders {

    PlacedOrder place(String email, String cardNumber, List<CartLine> lines);

    PlacedOrder order(String id);
}
