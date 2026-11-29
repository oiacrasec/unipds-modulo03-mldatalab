import { KeyValuePipe } from '@angular/common';
import { Component, DestroyRef, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { MatButtonModule } from '@angular/material/button';
import { MatCardModule } from '@angular/material/card';
import { MatIconModule } from '@angular/material/icon';
import { MatListModule } from '@angular/material/list';
import { MatProgressBarModule } from '@angular/material/progress-bar';

import { HealthApi } from '../../core/health/health-api';
import { HealthResponse } from '../../core/health/health.model';

type LoadState = 'loading' | 'loaded' | 'error';

const COMPONENT_LABELS: Record<string, string> = {
  database: 'PostgreSQL',
  redis: 'Redis',
};

@Component({
  selector: 'app-system-status',
  imports: [
    KeyValuePipe,
    MatButtonModule,
    MatCardModule,
    MatIconModule,
    MatListModule,
    MatProgressBarModule,
  ],
  templateUrl: './system-status.html',
  styleUrl: './system-status.scss',
})
export class SystemStatus {
  private readonly healthApi = inject(HealthApi);
  private readonly destroyRef = inject(DestroyRef);

  protected readonly state = signal<LoadState>('loading');
  protected readonly report = signal<HealthResponse | null>(null);

  constructor() {
    this.refresh();
  }

  protected refresh(): void {
    this.state.set('loading');
    this.healthApi
      .getHealth()
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (report) => {
          this.report.set(report);
          this.state.set('loaded');
        },
        error: () => {
          this.report.set(null);
          this.state.set('error');
        },
      });
  }

  protected labelFor(component: string): string {
    return COMPONENT_LABELS[component] ?? component;
  }
}
