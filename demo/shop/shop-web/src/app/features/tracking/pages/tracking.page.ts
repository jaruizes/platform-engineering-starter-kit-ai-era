import { ChangeDetectionStrategy, Component, effect, inject, input } from '@angular/core';
import { FormControl, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router } from '@angular/router';
import { ErrorChainComponent } from '../../../shared/error-chain.component';
import { MoneyPipe } from '../../../shared/money.pipe';
import { TrackingStore } from '../data-access/tracking.store';

/** Seguir mi envío. */
@Component({
  selector: 'app-tracking-page',
  standalone: true,
  imports: [ReactiveFormsModule, ErrorChainComponent, MoneyPipe],
  providers: [TrackingStore],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <h2>Seguir mi envío</h2>
    <p class="lead">Escribe el número de tu pedido y te decimos por dónde va.</p>
    <form (ngSubmit)="search()" class="inline">
      <label>Pedido <input [formControl]="orderId" placeholder="ORD-…" /></label>
      <button type="submit" [disabled]="orderId.invalid">Buscar</button>
    </form>
    @if (store.loading()) {
      <p>Buscando…</p>
    }
    @if (store.error(); as error) {
      <app-error-chain [error]="error" feature="Seguir mi envío" />
    }
    @if (store.tracking(); as tracking) {
      <div class="card">
        Pedido <strong>{{ tracking.order.id }}</strong> · {{ tracking.order.totalCents | money }} · <span class="pill">pagado</span>
      </div>
      @if (tracking.shipment; as shipment) {
        <p class="ok">🚚 En camino con {{ shipment.carrier }}. Seguimiento: <strong>{{ shipment.trackingCode }}</strong></p>
      } @else if (store.degraded()) {
        <app-error-chain [error]="{ status: 200, message: 'Ahora no podemos decirte dónde está el envío.', chain: tracking.unavailable }"
                         feature="Seguir mi envío" />
      } @else {
        <p class="card">⏳ Aún no ha salido del almacén.</p>
      }
    }
  `,
})
export class TrackingPage {
  readonly id = input<string>('');
  protected readonly store = inject(TrackingStore);
  private readonly router = inject(Router);
  protected readonly orderId = new FormControl('', { nonNullable: true, validators: [Validators.required] });

  constructor() {
    effect(() => {
      const id = this.id();
      if (id) {
        this.orderId.setValue(id);
        this.store.load(id);
      }
    });
  }

  protected search(): void {
    void this.router.navigate(['/envio', this.orderId.value.trim()]);
  }
}
