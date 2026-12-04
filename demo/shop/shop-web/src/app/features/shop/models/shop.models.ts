/** The shop's contracts, from shop-bff (contracts/openapi.yaml of shop-bff). */
export interface Product {
  readonly sku: string;
  readonly name: string;
  readonly priceCents: number;
  readonly available: number;
}

export interface CartLine {
  readonly sku: string;
  readonly quantity: number;
}

export interface OrderLine {
  readonly sku: string;
  readonly name: string;
  readonly quantity: number;
  readonly unitPriceCents: number;
}

export interface PlacedOrder {
  readonly id: string;
  readonly email: string;
  readonly status: string;
  readonly totalCents: number;
  readonly lines: readonly OrderLine[];
  readonly placedAt: string;
}
