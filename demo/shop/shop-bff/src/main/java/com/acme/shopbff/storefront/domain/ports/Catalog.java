package com.acme.shopbff.storefront.domain.ports;

import com.acme.shopbff.storefront.domain.model.Product;
import java.util.List;

/** shop-inventory. */
public interface Catalog {

    List<Product> products();
}
