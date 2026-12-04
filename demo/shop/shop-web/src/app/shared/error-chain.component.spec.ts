import { TestBed } from '@angular/core/testing';
import { describe, expect, it } from 'vitest';
import { ErrorChainComponent } from './error-chain.component';

describe('ErrorChainComponent', () => {
  it('shows the chain with the root cause last, and what to ask the platform', () => {
    const fixture = TestBed.createComponent(ErrorChainComponent);
    fixture.componentRef.setInput('error', { status: 503, message: 'No se puede comprar', chain: ['shop-orders', 'shop-payments-db'] });
    fixture.componentRef.setInput('feature', 'Comprar');
    fixture.detectChanges();
    const element: HTMLElement = fixture.nativeElement;
    expect(element.querySelector('code.root')?.textContent).toBe('shop-payments-db');
    expect(element.textContent).toContain('platformctl impact shop-payments-db');
    expect(element.textContent).toContain('platformctl diagnose "Comprar"');
  });
});
