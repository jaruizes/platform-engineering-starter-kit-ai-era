import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { beforeEach, describe, expect, it } from 'vitest';
import { TrackingStore } from './tracking.store';

describe('TrackingStore', () => {
  let store: TrackingStore;
  let http: HttpTestingController;
  const order = { id: 'ORD-1', email: 'a@b', status: 'PAID', totalCents: 100, placedAt: '' };

  beforeEach(() => {
    TestBed.configureTestingModule({ providers: [TrackingStore, provideHttpClient(), provideHttpClientTesting()] });
    store = TestBed.inject(TrackingStore);
    http = TestBed.inject(HttpTestingController);
  });

  it('shows the order without its shipment when shipments fails (degraded)', () => {
    store.load('ORD-1');
    http.expectOne('/api/orders/ORD-1/tracking').flush({ order, shipment: null, unavailable: ['shop-shipments'] });
    expect(store.tracking()?.order.id).toBe('ORD-1');
    expect(store.degraded()).toBe(true);
  });

  it('reports what failed when the order cannot be read', () => {
    store.load('ORD-1');
    http.expectOne('/api/orders/ORD-1/tracking').flush({ chain: ['shop-orders'] }, { status: 503, statusText: 'x' });
    expect(store.error()?.chain).toEqual(['shop-orders']);
    expect(store.degraded()).toBe(false);
  });
});
