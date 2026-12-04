package com.acme.shopinventory.stock.business;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.acme.shopinventory.stock.domain.exceptions.OutOfStockException;
import com.acme.shopinventory.stock.domain.exceptions.UnknownProductException;
import com.acme.shopinventory.stock.domain.model.Product;
import com.acme.shopinventory.stock.domain.model.StockLine;
import com.acme.shopinventory.stock.domain.ports.ProductRepository;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import org.junit.jupiter.api.Test;

class StockServiceTest {

    private final InMemoryProducts products = new InMemoryProducts(
            new Product("MUG-01", "Mug", 1290, 10), new Product("CAP-01", "Cap", 1890, 1));
    private final StockService stock = new StockService(products);

    @Test
    void givenEnoughUnits_whenAnOrderReserves_thenEveryLineIsReservedAtItsPrice() {
        var lines = stock.reserve("o-1", List.of(new StockLine("MUG-01", 2), new StockLine("CAP-01", 1)));

        assertThat(lines).extracting("sku", "quantity", "unitPriceCents")
                .containsExactly(org.assertj.core.groups.Tuple.tuple("MUG-01", 2, 1290L),
                        org.assertj.core.groups.Tuple.tuple("CAP-01", 1, 1890L));
        assertThat(products.findBySku("MUG-01")).map(Product::available).contains(8);
        assertThat(products.findBySku("CAP-01")).map(Product::available).contains(0);
    }

    @Test
    void givenOneLineWithoutStock_whenAnOrderReserves_thenNothingIsReserved() {
        assertThatThrownBy(() -> stock.reserve("o-2", List.of(new StockLine("MUG-01", 1), new StockLine("CAP-01", 2))))
                .isInstanceOf(OutOfStockException.class).hasMessageContaining("CAP-01");
        assertThat(products.findBySku("MUG-01")).map(Product::available).contains(10);
    }

    @Test
    void givenAnUnknownProduct_whenAnOrderReserves_thenItIsRefused() {
        assertThatThrownBy(() -> stock.reserve("o-3", List.of(new StockLine("NOPE", 1))))
                .isInstanceOf(UnknownProductException.class);
        assertThatThrownBy(() -> stock.reserve("o-4", List.of())).isInstanceOf(IllegalArgumentException.class);
    }

    @Test
    void theProductsAreListed() {
        assertThat(stock.products()).hasSize(2);
    }

    static class InMemoryProducts implements ProductRepository {
        private final Map<String, Product> bySku = new LinkedHashMap<>();

        InMemoryProducts(Product... products) {
            for (Product p : products) {
                bySku.put(p.sku(), p);
            }
        }

        @Override
        public List<Product> findAll() {
            return new ArrayList<>(bySku.values());
        }

        @Override
        public Optional<Product> findBySku(String sku) {
            return Optional.ofNullable(bySku.get(sku));
        }

        @Override
        public void save(Product product) {
            bySku.put(product.sku(), product);
        }
    }
}
