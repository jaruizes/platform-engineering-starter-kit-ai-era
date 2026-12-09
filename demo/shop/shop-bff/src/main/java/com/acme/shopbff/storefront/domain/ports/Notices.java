package com.acme.shopbff.storefront.domain.ports;

import com.acme.shopbff.storefront.domain.model.Notice;
import java.util.List;

/** shop-notifications. */
public interface Notices {

    List<Notice> of(String email);
}
