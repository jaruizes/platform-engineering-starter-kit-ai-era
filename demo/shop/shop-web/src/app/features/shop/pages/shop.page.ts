import { ChangeDetectionStrategy, Component, OnInit, inject } from '@angular/core';
import { FormControl, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { ErrorChainComponent } from '../../../shared/error-chain.component';
import { MoneyPipe } from '../../../shared/money.pipe';
import { ProductListComponent } from '../components/product-list.component';
import { ShopApi } from '../data-access/shop.api';
import { ShopStore } from '../data-access/shop.store';

/** Comprar: choose products and pay. */
@Component({
  selector: 'app-shop-page',
  standalone: true,
  imports: [ReactiveFormsModule, RouterLink, ErrorChainComponent, MoneyPipe, ProductListComponent],
  providers: [ShopApi, ShopStore],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <h2>Comprar</h2>
    <p class="lead">Lo que todo equipo de plataforma necesita. Pago al momento y envío con aviso.</p>
    @if (store.error(); as error) {
      <app-error-chain [error]="error" feature="Comprar" />
    }
    @if (store.loading()) {
      <p>Cargando productos…</p>
    }
    <app-product-list [products]="store.products()" (add)="store.add($event)" />

    @if (store.cart().length > 0) {
      <form [formGroup]="form" (ngSubmit)="pay()" class="checkout">
        <h3>🛒 Tu carrito · {{ store.totalCents() | money }}</h3>
        <ul>
          @for (line of store.cart(); track line.sku) {
            <li>{{ line.quantity }} × {{ line.sku }}</li>
          }
        </ul>
        <label>Email <input type="email" formControlName="email" autocomplete="email" /></label>
        <label>Tarjeta <input formControlName="cardNumber" autocomplete="cc-number" /></label>
        <p class="hint">Cualquier tarjeta se acepta salvo las que acaban en 0000.</p>
        <div class="actions">
          <button type="submit" [disabled]="form.invalid || store.paying()">Pagar {{ store.totalCents() | money }}</button>
          <button type="button" class="secondary" (click)="store.clear()">Vaciar</button>
        </div>
      </form>
    }
    @if (store.order(); as order) {
      <p class="ok" role="status">
        🎉 Pedido <strong>{{ order.id }}</strong> pagado ({{ order.totalCents | money }}).
        <a [routerLink]="['/envio', order.id]">Seguir mi envío</a> ·
        <a [routerLink]="['/avisos']" [queryParams]="{ email: order.email }">Mis avisos</a>
      </p>
    }
  `,
})
export class ShopPage implements OnInit {
  protected readonly store = inject(ShopStore);
  protected readonly form = new FormGroup({
    email: new FormControl('ana@example.com', { nonNullable: true, validators: [Validators.required, Validators.email] }),
    cardNumber: new FormControl('4242 4242 4242 4242', { nonNullable: true, validators: [Validators.required] }),
  });

  ngOnInit(): void {
    this.store.load();
  }

  protected pay(): void {
    const { email, cardNumber } = this.form.getRawValue();
    this.store.checkout(email, cardNumber);
  }
}
