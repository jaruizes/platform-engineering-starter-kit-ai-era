import { DatePipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, effect, inject, input } from '@angular/core';
import { FormControl, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router } from '@angular/router';
import { ErrorChainComponent } from '../../../shared/error-chain.component';
import { NoticesStore } from '../data-access/notices.store';

/** Recibir avisos. */
@Component({
  selector: 'app-notices-page',
  standalone: true,
  imports: [DatePipe, ReactiveFormsModule, ErrorChainComponent],
  providers: [NoticesStore],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <h2>Mis avisos</h2>
    <p class="lead">Los emails que te hemos enviado sobre tus pedidos.</p>
    <form (ngSubmit)="search()" class="inline">
      <label>Email <input type="email" [formControl]="emailControl" /></label>
      <button type="submit" [disabled]="emailControl.invalid">Ver avisos</button>
    </form>
    @if (store.error(); as error) {
      <app-error-chain [error]="error" feature="Recibir avisos" />
    }
    @if (store.loaded() && !store.error()) {
      <ul class="notices">
        @for (notice of store.notices(); track notice.orderId + notice.kind) {
          <li><span aria-hidden="true">🔔</span><time>{{ notice.at | date: 'short' }}</time> {{ notice.text }}</li>
        } @empty {
          <li>No tienes avisos.</li>
        }
      </ul>
    }
  `,
})
export class NoticesPage {
  /** ?email= of the route. */
  readonly email = input<string>('');
  protected readonly store = inject(NoticesStore);
  private readonly router = inject(Router);
  protected readonly emailControl = new FormControl('ana@example.com', {
    nonNullable: true, validators: [Validators.required, Validators.email],
  });

  constructor() {
    effect(() => {
      const email = this.email();
      if (email) {
        this.emailControl.setValue(email);
        this.store.load(email);
      }
    });
  }

  protected search(): void {
    void this.router.navigate(['/avisos'], { queryParams: { email: this.emailControl.value } });
  }
}
