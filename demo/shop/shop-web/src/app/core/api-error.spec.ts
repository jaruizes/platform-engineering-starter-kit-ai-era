import { HttpErrorResponse } from '@angular/common/http';
import { describe, expect, it } from 'vitest';
import { toApiError } from './api-error';

describe('toApiError', () => {
  it('keeps the chain of failing pieces', () => {
    const error = toApiError(new HttpErrorResponse({
      status: 503,
      error: { error: 'shop-orders is not available', chain: ['shop-orders', 'shop-payments', 'shop-payments-db'] },
    }));
    expect(error.chain).toEqual(['shop-orders', 'shop-payments', 'shop-payments-db']);
    expect(error.message).toContain('shop-orders');
  });

  it('blames the BFF when nothing answers', () => {
    expect(toApiError(new HttpErrorResponse({ status: 0 })).chain).toEqual(['shop-bff']);
    expect(toApiError(new HttpErrorResponse({ status: 502 })).chain).toEqual(['shop-bff']);
  });

  it('copes with errors without a body', () => {
    expect(toApiError(new HttpErrorResponse({ status: 409 })).message).toBe('Error 409');
    expect(toApiError('boom').status).toBe(-1);
  });
});
