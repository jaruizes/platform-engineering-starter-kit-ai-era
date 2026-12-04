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
        <li>
          <span class="name">{{ product.name }}</span>
          <span class="price">{{ product.priceCents | money }}</span>
          <span class="stock">{{ product.available }} disponibles</span>
          <button type="button" [disabled]="product.available === 0" (click)="add.emit(product.sku)">Añadir</button>
        </li>
      }
    </ul>
  `,
})
export class ProductListComponent {
  readonly products = input.required<readonly Product[]>();
  readonly add = output<string>();
}
