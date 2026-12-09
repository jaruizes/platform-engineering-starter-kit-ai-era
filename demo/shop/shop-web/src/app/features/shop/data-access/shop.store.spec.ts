import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { beforeEach, describe, expect, it } from 'vitest';
import { ShopApi } from './shop.api';
import { ShopStore } from './shop.store';

describe('ShopStore', () => {
  let store: ShopStore;
  let http: HttpTestingController;
  const mug = { sku: 'MUG-01', name: 'Taza', priceCents: 1290, available: 5 };

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [ShopApi, ShopStore, provideHttpClient(), provideHttpClientTesting()],
    });
    store = TestBed.inject(ShopStore);
    http = TestBed.inject(HttpTestingController);
  });

  it('loads the products and adds them to the cart', () => {
    store.load();
    http.expectOne('/api/products').flush([mug]);
    store.add('MUG-01');
    store.add('MUG-01');
    expect(store.cart()).toEqual([{ sku: 'MUG-01', quantity: 2 }]);
    expect(store.totalCents()).toBe(2580);
  });

  it('pays the cart and empties it', () => {
    store.load();
    http.expectOne('/api/products').flush([mug]);
    store.add('MUG-01');
    store.checkout('ana@example.com', '4242424242424242');
    const request = http.expectOne('/api/checkout');
    expect(request.request.body.lines).toEqual([{ sku: 'MUG-01', quantity: 1 }]);
    request.flush({ id: 'ORD-1', email: 'ana@example.com', status: 'PAID', totalCents: 1290, lines: [], placedAt: '' });
    http.expectOne('/api/products').flush([mug]);
    expect(store.order()?.id).toBe('ORD-1');
    expect(store.cart()).toEqual([]);
  });

  it('keeps the chain of what failed when buying fails', () => {
    store.add('MUG-01');
    store.checkout('ana@example.com', '4242424242424242');
    http.expectOne('/api/checkout').flush(
      { error: 'shop-orders is not available', chain: ['shop-orders', 'shop-payments', 'shop-payments-db'] },
      { status: 503, statusText: 'Service Unavailable' });
    expect(store.error()?.chain).toEqual(['shop-orders', 'shop-payments', 'shop-payments-db']);
    expect(store.cart()).toHaveLength(1);
    store.clear();
    expect(store.cart()).toEqual([]);
  });
});
