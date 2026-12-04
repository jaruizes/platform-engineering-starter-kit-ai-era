import { Injectable, computed, inject, signal } from '@angular/core';
import { ApiError, toApiError } from '../../../core/api-error';
import { CartLine, PlacedOrder, Product } from '../models/shop.models';
import { ShopApi } from './shop.api';

/** The products, the cart and the checkout (feature Comprar). */
@Injectable()
export class ShopStore {
  private readonly api = inject(ShopApi);
  private readonly state = signal({
    products: [] as readonly Product[],
    cart: [] as readonly CartLine[],
    loading: false,
    paying: false,
    error: null as ApiError | null,
    order: null as PlacedOrder | null,
  });

  readonly products = computed(() => this.state().products);
  readonly cart = computed(() => this.state().cart);
  readonly loading = computed(() => this.state().loading);
  readonly paying = computed(() => this.state().paying);
  readonly error = computed(() => this.state().error);
  readonly order = computed(() => this.state().order);
  readonly totalCents = computed(() => this.state().cart.reduce((total, line) =>
    total + line.quantity * (this.state().products.find(p => p.sku === line.sku)?.priceCents ?? 0), 0));

  load(): void {
    this.state.update(s => ({ ...s, loading: true, error: null }));
    this.api.products().subscribe({
      next: products => this.state.update(s => ({ ...s, products, loading: false })),
      error: (e: unknown) => this.state.update(s => ({ ...s, loading: false, error: toApiError(e) })),
    });
  }

  add(sku: string): void {
    this.state.update(s => {
      const line = s.cart.find(l => l.sku === sku);
      const cart = line
        ? s.cart.map(l => (l.sku === sku ? { sku, quantity: l.quantity + 1 } : l))
        : [...s.cart, { sku, quantity: 1 }];
      return { ...s, cart, order: null };
    });
  }

  clear(): void {
    this.state.update(s => ({ ...s, cart: [] }));
  }

  checkout(email: string, cardNumber: string): void {
    this.state.update(s => ({ ...s, paying: true, error: null, order: null }));
    this.api.checkout(email, cardNumber, this.state().cart).subscribe({
      next: order => {
        this.state.update(s => ({ ...s, paying: false, order, cart: [] }));
        this.load();
      },
      error: (e: unknown) => this.state.update(s => ({ ...s, paying: false, error: toApiError(e) })),
    });
  }
}
