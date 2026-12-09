package com.acme.shoporders.checkout.domain.ports;

import com.acme.shoporders.checkout.domain.model.OrderLine;
import com.acme.shoporders.checkout.domain.model.WantedLine;
import java.util.List;

/** shop-inventory: reserves the stock of an order, all lines or none. */
public interface Inventory {

    List<OrderLine> reserve(String orderId, List<WantedLine> lines);
}
