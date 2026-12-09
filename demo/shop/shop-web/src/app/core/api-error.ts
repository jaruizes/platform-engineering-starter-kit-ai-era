import { HttpErrorResponse } from '@angular/common/http';

/**
 * An error of the shop's API. When a piece behind the BFF fails, `chain`
 * names the failing pieces from the service the BFF called down to the root
 * cause (for example shop-orders, shop-payments, shop-payments-db).
 */
export interface ApiError {
  readonly status: number;
  readonly message: string;
  readonly chain: readonly string[];
}

export function toApiError(error: unknown): ApiError {
  if (error instanceof HttpErrorResponse) {
    const body = (error.error ?? {}) as { error?: unknown; chain?: unknown };
    const chain = Array.isArray(body.chain) ? body.chain.map(String) : [];
    if (error.status === 0) {
      return { status: 0, message: 'La tienda no responde (shop-bff no está disponible).', chain: ['shop-bff'] };
    }
    if (error.status === 502 || error.status === 504) {
      return { status: error.status, message: 'La tienda no responde (shop-bff no está disponible).', chain: ['shop-bff'] };
    }
    const message = typeof body.error === 'string' ? body.error : `Error ${error.status}`;
    return { status: error.status, message, chain };
  }
  return { status: -1, message: 'Error inesperado', chain: [] };
}
