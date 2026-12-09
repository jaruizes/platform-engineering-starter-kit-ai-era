package com.acme.shopinventory.stock.business;

import com.acme.shopinventory.stock.domain.exceptions.UnknownProductException;
import com.acme.shopinventory.stock.domain.model.Product;
import com.acme.shopinventory.stock.domain.model.ReservedLine;
import com.acme.shopinventory.stock.domain.model.StockLine;
import com.acme.shopinventory.stock.domain.ports.ProductRepository;
import java.util.ArrayList;
import java.util.List;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/** The products for sale, and the reservation of their units for an order: all lines or none. */
@Service
public class StockService {

    private final ProductRepository products;

    public StockService(ProductRepository products) {
        this.products = products;
    }

    @Transactional(readOnly = true)
    public List<Product> products() {
        return products.findAll();
    }

    @Transactional
    public List<ReservedLine> reserve(String orderId, List<StockLine> lines) {
        if (lines == null || lines.isEmpty()) {
            throw new IllegalArgumentException("An order needs at least one line");
        }
        List<Product> reserved = new ArrayList<>();
        List<ReservedLine> result = new ArrayList<>();
        for (StockLine line : lines) {
            Product product = products.findBySku(line.sku())
                    .orElseThrow(() -> new UnknownProductException(line.sku()));
            reserved.add(product.reserve(line.quantity()));
            result.add(new ReservedLine(product.sku(), product.name(), line.quantity(), product.priceCents()));
        }
        reserved.forEach(products::save);
        return result;
    }
}
