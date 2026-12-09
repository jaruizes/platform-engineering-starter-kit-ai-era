import { Pipe, PipeTransform } from '@angular/core';

/** Cents to euros, as the shop shows prices. */
@Pipe({ name: 'money', standalone: true })
export class MoneyPipe implements PipeTransform {
  private readonly format = new Intl.NumberFormat('es-ES', { style: 'currency', currency: 'EUR' });

  transform(cents: number | null | undefined): string {
    return this.format.format((cents ?? 0) / 100);
  }
}
