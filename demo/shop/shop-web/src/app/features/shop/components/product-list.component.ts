import { ChangeDetectionStrategy, Component, input, output } from '@angular/core';
import { MoneyPipe } from '../../../shared/money.pipe';
import { Product } from '../models/shop.models';

@Component({
  selector: 'app-product-list',
  standalone: true,
  imports: [MoneyPipe],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <ul class="products">
      @for (product of products(); track product.sku) {
        <li class="product">
          <div class="tile" [class]="'tile tile-' + look(product.sku).kind" aria-hidden="true">{{ look(product.sku).icon }}</div>
          <div class="product-body">
            <span class="name">{{ product.name }}</span>
            <div class="product-meta">
              <span class="price">{{ product.priceCents | money }}</span>
              <span class="stock" [class.out]="product.available === 0">
                {{ product.available === 0 ? 'Agotado' : product.available + ' disponibles' }}
              </span>
            </div>
            <button type="button" [disabled]="product.available === 0" (click)="add.emit(product.sku)">Añadir al carrito</button>
          </div>
        </li>
      }
    </ul>
  `,
})
export class ProductListComponent {
  readonly products = input.required<readonly Product[]>();
  readonly add = output<string>();

  /** The tile of a product, from the prefix of its SKU (MUG-01, TEE-01...). */
  protected look(sku: string): { kind: string; icon: string } {
    const looks: Record<string, string> = { mug: '☕', tee: '👕', book: '📘', cap: '🧢' };
    const kind = sku.split('-')[0].toLowerCase();
    return kind in looks ? { kind, icon: looks[kind] } : { kind: 'other', icon: '🎁' };
  }
}
