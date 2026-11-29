import { TestBed } from '@angular/core/testing';
import { Observable, of, throwError } from 'rxjs';

import { HealthApi } from '../../core/health/health-api';
import { HealthResponse } from '../../core/health/health.model';
import { SystemStatus } from './system-status';

const healthyReport: HealthResponse = {
  status: 'ok',
  app: 'ML Data Lab',
  environment: 'development',
  checks: {
    database: { status: 'ok', detail: null },
    redis: { status: 'ok', detail: null },
  },
};

async function render(response: Observable<HealthResponse>): Promise<HTMLElement> {
  TestBed.configureTestingModule({
    imports: [SystemStatus],
    providers: [{ provide: HealthApi, useValue: { getHealth: () => response } }],
  });
  const fixture = TestBed.createComponent(SystemStatus);
  await fixture.whenStable();
  return fixture.nativeElement as HTMLElement;
}

describe('SystemStatus', () => {
  it('lists each backend dependency with its availability', async () => {
    const element = await render(of(healthyReport));

    expect(element.textContent).toContain('Todos os serviços estão operacionais.');
    expect(element.textContent).toContain('PostgreSQL');
    expect(element.textContent).toContain('Redis');
  });

  it('shows the unavailable dependency when the backend is degraded', async () => {
    const degradedReport: HealthResponse = {
      ...healthyReport,
      status: 'degraded',
      checks: { ...healthyReport.checks, redis: { status: 'unavailable', detail: 'Timeout' } },
    };

    const element = await render(of(degradedReport));

    expect(element.textContent).toContain('Há serviços indisponíveis.');
    expect(element.textContent).toContain('Indisponível');
    expect(element.textContent).toContain('(Timeout)');
  });

  it('shows an error message when the backend cannot be reached', async () => {
    const element = await render(throwError(() => new Error('offline')));

    expect(element.querySelector('[role="alert"]')?.textContent).toContain(
      'Não foi possível contatar o backend',
    );
  });
});
