import { ChangeDetectionStrategy, Component, input } from '@angular/core';
import { ApiError } from '../core/api-error';

/** Shows an API error and, when a piece behind the shop failed, the chain down to the root cause. */
@Component({
  selector: 'app-error-chain',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="error" role="alert">
      <strong>⚠️ {{ error().message }}</strong>
      @if (error().chain.length > 0) {
        <p>
          Lo que falla:
          @for (piece of error().chain; track piece; let last = $last) {
            <code [class.root]="last">{{ piece }}</code>@if (!last) { → }
          }
        </p>
        <p class="hint">
          Pregunta a la plataforma qué se cae y quién lo arregla:
          <code>platformctl impact {{ error().chain[error().chain.length - 1] }}</code>
          @if (feature()) { o <code>platformctl diagnose "{{ feature() }}"</code> }
        </p>
      }
    </div>
  `,
})
export class ErrorChainComponent {
  readonly error = input.required<ApiError>();
  readonly feature = input<string>('');
}
