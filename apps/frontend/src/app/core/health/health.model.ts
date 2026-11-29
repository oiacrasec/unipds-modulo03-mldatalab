/** Contrato de `GET /health` do backend. */
export interface ComponentHealth {
  status: 'ok' | 'unavailable';
  detail: string | null;
}

export interface HealthResponse {
  status: 'ok' | 'degraded';
  app: string;
  environment: string;
  checks: Record<string, ComponentHealth>;
}
