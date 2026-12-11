import { Routes } from '@angular/router';

/**
 * Every route is a lazily loaded standalone component. The application uses
 * the hash location strategy (see `main.ts`) so that deep links keep working
 * on GitHub Pages, which serves static files without a rewrite rule.
 */
export const routes: Routes = [
  {
    path: '',
    pathMatch: 'full',
    title: 'Malware Detection Research — Deep Learning & Correlation-Based Feature Selection',
    loadComponent: () =>
      import('./pages/overview/overview.page').then((m) => m.OverviewPage),
  },
  {
    path: 'dataset',
    title: 'Dataset Explorer — Malware Detection Research',
    loadComponent: () =>
      import('./pages/dataset/dataset.page').then((m) => m.DatasetPage),
  },
  {
    path: 'methodology',
    title: 'Methodology — Malware Detection Research',
    loadComponent: () =>
      import('./pages/methodology/methodology.page').then((m) => m.MethodologyPage),
  },
  {
    path: 'features',
    title: 'Feature Selection Explorer — Malware Detection Research',
    loadComponent: () =>
      import('./pages/features/features.page').then((m) => m.FeaturesPage),
  },
  {
    path: 'architecture',
    title: 'Deep Learning Architecture — Malware Detection Research',
    loadComponent: () =>
      import('./pages/architecture/architecture.page').then((m) => m.ArchitecturePage),
  },
  {
    path: 'results',
    title: 'Experiment Results — Malware Detection Research',
    loadComponent: () =>
      import('./pages/results/results.page').then((m) => m.ResultsPage),
  },
  {
    path: 'notebook',
    title: 'Notebook — Malware Detection Research',
    loadComponent: () =>
      import('./pages/notebook/notebook.page').then((m) => m.NotebookPage),
  },
  {
    path: 'findings',
    title: 'Conclusions & Limitations — Malware Detection Research',
    loadComponent: () =>
      import('./pages/findings/findings.page').then((m) => m.FindingsPage),
  },
  {
    path: 'reference',
    title: 'Research Reference — Malware Detection Research',
    loadComponent: () =>
      import('./pages/reference/reference.page').then((m) => m.ReferencePage),
  },
  {
    path: 'prediction',
    title: 'Live Prediction — Malware Detection Research',
    loadComponent: () =>
      import('./pages/prediction/prediction.page').then((m) => m.PredictionPage),
  },
  { path: '**', redirectTo: '' },
];
