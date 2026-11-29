import { Routes } from '@angular/router';

import { SystemStatus } from './features/system-status/system-status';

export const routes: Routes = [
  { path: '', component: SystemStatus, title: 'Status do sistema | ML Data Lab' },
  { path: '**', redirectTo: '' },
];
