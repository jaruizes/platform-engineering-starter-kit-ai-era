import { HttpClient } from '@angular/common/http';
import { Injectable, computed, inject, signal } from '@angular/core';
import { ApiError, toApiError } from '../../../core/api-error';
import { Notice } from '../models/notice.models';

/** Recibir avisos: the notices of a customer. */
@Injectable()
export class NoticesStore {
  private readonly http = inject(HttpClient);
  private readonly state = signal({ notices: [] as readonly Notice[], loaded: false, error: null as ApiError | null });

  readonly notices = computed(() => this.state().notices);
  readonly loaded = computed(() => this.state().loaded);
  readonly error = computed(() => this.state().error);

  load(email: string): void {
    this.http.get<Notice[]>('/api/notices', { params: { email } }).subscribe({
      next: notices => this.state.set({ notices, loaded: true, error: null }),
      error: (e: unknown) => this.state.set({ notices: [], loaded: true, error: toApiError(e) }),
    });
  }
}
