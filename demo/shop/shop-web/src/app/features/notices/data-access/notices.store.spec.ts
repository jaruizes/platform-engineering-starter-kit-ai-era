import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { beforeEach, describe, expect, it } from 'vitest';
import { NoticesStore } from './notices.store';

describe('NoticesStore', () => {
  let store: NoticesStore;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({ providers: [NoticesStore, provideHttpClient(), provideHttpClientTesting()] });
    store = TestBed.inject(NoticesStore);
    http = TestBed.inject(HttpTestingController);
  });

  it('loads the notices of a customer', () => {
    store.load('ana@example.com');
    http.expectOne(r => r.url === '/api/notices' && r.params.get('email') === 'ana@example.com')
      .flush([{ orderId: 'ORD-1', kind: 'ORDER_PAID', text: 'Pagado', at: '' }]);
    expect(store.notices()).toHaveLength(1);
  });

  it('reports a failing notifications service', () => {
    store.load('ana@example.com');
    http.expectOne(() => true).flush({ chain: ['shop-notifications'] }, { status: 503, statusText: 'x' });
    expect(store.error()?.chain).toEqual(['shop-notifications']);
  });
});
