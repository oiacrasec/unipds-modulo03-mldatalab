import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';

import { HealthApi } from './health-api';
import { HealthResponse } from './health.model';

const degradedReport: HealthResponse = {
  status: 'degraded',
  app: 'ML Data Lab',
  environment: 'development',
  checks: {
    database: { status: 'ok', detail: null },
    redis: { status: 'unavailable', detail: 'ConnectionError' },
  },
};

describe('HealthApi', () => {
  let api: HealthApi;
  let httpTesting: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    api = TestBed.inject(HealthApi);
    httpTesting = TestBed.inject(HttpTestingController);
  });

  afterEach(() => httpTesting.verify());

  it('returns the report when the backend is healthy', () => {
    const healthyReport: HealthResponse = { ...degradedReport, status: 'ok' };
    let received: HealthResponse | undefined;

    api.getHealth().subscribe((report) => (received = report));
    httpTesting.expectOne('/health').flush(healthyReport);

    expect(received).toEqual(healthyReport);
  });

  it('returns the degraded report sent with HTTP 503', () => {
    let received: HealthResponse | undefined;

    api.getHealth().subscribe((report) => (received = report));
    httpTesting
      .expectOne('/health')
      .flush(degradedReport, { status: 503, statusText: 'Service Unavailable' });

    expect(received).toEqual(degradedReport);
  });

  it('propagates errors that do not carry a health report', () => {
    let failed = false;

    api.getHealth().subscribe({ error: () => (failed = true) });
    httpTesting.expectOne('/health').error(new ProgressEvent('network error'));

    expect(failed).toBe(true);
  });
});
