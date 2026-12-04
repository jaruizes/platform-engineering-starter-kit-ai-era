package com.acme.shopinventory.stock.infrastructure.persistence;

import com.acme.shopinventory.stock.domain.model.Product;
import com.acme.shopinventory.stock.domain.ports.ProductRepository;
import java.util.List;
import java.util.Optional;
import org.springframework.data.domain.Sort;
import org.springframework.stereotype.Component;

@Component
class JpaProductRepository implements ProductRepository {

    private final ProductJpaRepository jpa;

    JpaProductRepository(ProductJpaRepository jpa) {
        this.jpa = jpa;
    }

    @Override
    public List<Product> findAll() {
        return jpa.findAll(Sort.by("name")).stream().map(JpaProductRepository::toDomain).toList();
    }

    @Override
    public Optional<Product> findBySku(String sku) {
        return jpa.findById(sku).map(JpaProductRepository::toDomain);
    }

    @Override
    public void save(Product product) {
        jpa.save(new ProductEntity(product.sku(), product.name(), product.priceCents(), product.available()));
    }

    private static Product toDomain(ProductEntity e) {
        return new Product(e.getSku(), e.getName(), e.getPriceCents(), e.getAvailable());
    }
}
