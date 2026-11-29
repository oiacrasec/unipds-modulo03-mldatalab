import { HttpClient, HttpErrorResponse, HttpStatusCode } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { catchError, Observable, of, throwError } from 'rxjs';

import { HealthResponse } from './health.model';

@Injectable({ providedIn: 'root' })
export class HealthApi {
  private readonly http = inject(HttpClient);

  /**
   * O backend responde 503 com o mesmo relatório quando alguma dependência está fora do ar;
   * nesse caso o relatório é devolvido normalmente para que a tela mostre o detalhe.
   */
  getHealth(): Observable<HealthResponse> {
    return this.http
      .get<HealthResponse>('/health')
      .pipe(
        catchError((error: HttpErrorResponse) =>
          error.status === HttpStatusCode.ServiceUnavailable && isHealthResponse(error.error)
            ? of(error.error)
            : throwError(() => error),
        ),
      );
  }
}

function isHealthResponse(value: unknown): value is HealthResponse {
  return typeof value === 'object' && value !== null && 'checks' in value && 'status' in value;
}
