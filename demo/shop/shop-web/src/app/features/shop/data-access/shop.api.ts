import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { CartLine, PlacedOrder, Product } from '../models/shop.models';

/** shop-bff: GET /api/products and POST /api/checkout. */
@Injectable()
export class ShopApi {
  private readonly http = inject(HttpClient);

  products(): Observable<Product[]> {
    return this.http.get<Product[]>('/api/products');
  }

  checkout(email: string, cardNumber: string, lines: readonly CartLine[]): Observable<PlacedOrder> {
    return this.http.post<PlacedOrder>('/api/checkout', { email, cardNumber, lines });
  }
}
