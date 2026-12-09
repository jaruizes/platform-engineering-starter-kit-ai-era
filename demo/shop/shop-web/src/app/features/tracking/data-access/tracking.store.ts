import { HttpClient } from '@angular/common/http';
import { Injectable, computed, inject, signal } from '@angular/core';
import { ApiError, toApiError } from '../../../core/api-error';
import { Tracking } from '../models/tracking.models';

/** Seguir mi envío: the order and, when shop-shipments answers, its shipment. */
@Injectable()
export class TrackingStore {
  private readonly http = inject(HttpClient);
  private readonly state = signal({ tracking: null as Tracking | null, loading: false, error: null as ApiError | null });

  readonly tracking = computed(() => this.state().tracking);
  readonly loading = computed(() => this.state().loading);
  readonly error = computed(() => this.state().error);
  /** Degraded: the order is shown, but a piece behind the shipment failed. */
  readonly degraded = computed(() => (this.state().tracking?.unavailable.length ?? 0) > 0);

  load(orderId: string): void {
    this.state.set({ tracking: null, loading: true, error: null });
    this.http.get<Tracking>(`/api/orders/${encodeURIComponent(orderId)}/tracking`).subscribe({
      next: tracking => this.state.set({ tracking, loading: false, error: null }),
      error: (e: unknown) => this.state.set({ tracking: null, loading: false, error: toApiError(e) }),
    });
  }
}
