export interface TrackedOrder {
  readonly id: string;
  readonly email: string;
  readonly status: string;
  readonly totalCents: number;
  readonly placedAt: string;
}

export interface Shipment {
  readonly orderId: string;
  readonly status: string;
  readonly carrier: string;
  readonly trackingCode: string;
  readonly dispatchedAt: string;
}

/** GET /api/orders/{id}/tracking of shop-bff: `unavailable` names what failed when the shipment is missing. */
export interface Tracking {
  readonly order: TrackedOrder;
  readonly shipment: Shipment | null;
  readonly unavailable: readonly string[];
}
