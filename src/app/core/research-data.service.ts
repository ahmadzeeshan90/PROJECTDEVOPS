import { HttpClient } from '@angular/common/http';
import { Injectable, computed, inject, signal } from '@angular/core';
import { forkJoin } from 'rxjs';

import {
  DatasetSummary,
  ExperimentResults,
  FeatureSelection,
  ResearchSummary,
} from './research.models';

export interface ResearchBundle {
  dataset: DatasetSummary;
  features: FeatureSelection;
  experiments: ExperimentResults;
  summary: ResearchSummary;
}

/**
 * Loads the four static JSON payloads that `scripts/export_research_results.py`
 * produces. Everything is served from the site itself, so the application
 * works on GitHub Pages without any backend.
 */
@Injectable({ providedIn: 'root' })
export class ResearchDataService {
  private readonly http = inject(HttpClient);

  private readonly bundle = signal<ResearchBundle | null>(null);
  private readonly failure = signal<string | null>(null);

  readonly data = this.bundle.asReadonly();
  readonly error = this.failure.asReadonly();
  readonly loading = computed(() => this.bundle() === null && this.failure() === null);

  readonly dataset = computed(() => this.bundle()?.dataset ?? null);
  readonly features = computed(() => this.bundle()?.features ?? null);
  readonly experiments = computed(() => this.bundle()?.experiments ?? null);
  readonly summary = computed(() => this.bundle()?.summary ?? null);

  constructor() {
    this.load();
  }

  private load(): void {
    forkJoin({
      dataset: this.http.get<DatasetSummary>('data/dataset-summary.json'),
      features: this.http.get<FeatureSelection>('data/feature-selection.json'),
      experiments: this.http.get<ExperimentResults>('data/experiment-results.json'),
      summary: this.http.get<ResearchSummary>('data/research-summary.json'),
    }).subscribe({
      next: (bundle) => this.bundle.set(bundle),
      error: () =>
        this.failure.set(
          'The research data files could not be loaded. Run scripts/export_research_results.py ' +
            'and make sure the JSON is served from the data/ folder.',
        ),
    });
  }

  /**
   * Helper used by the templates: turns a possibly-missing metric into a
   * displayable percentage, or `null` when the value is unavailable.
   */
  static asPercent(value: number | null | undefined, digits = 2): string | null {
    if (value === null || value === undefined || Number.isNaN(value)) {
      return null;
    }
    return `${(value * 100).toFixed(digits)}%`;
  }

  static metricOrigin(
    measured: unknown,
    published: unknown,
  ): 'measured' | 'published-reference' | 'unavailable' {
    if (measured) {
      return 'measured';
    }
    if (published) {
      return 'published-reference';
    }
    return 'unavailable';
  }

  /** Compact, human readable number formatting used across the site. */
  static formatNumber(value: number | null | undefined): string {
    if (value === null || value === undefined || Number.isNaN(value)) {
      return '—';
    }
    return new Intl.NumberFormat('en-US').format(value);
  }

  /** Signed percentage-point difference between two ratios. */
  static deltaPoints(a: number | null, b: number | null): string | null {
    if (a === null || b === null || a === undefined || b === undefined) {
      return null;
    }
    const delta = (a - b) * 100;
    const sign = delta > 0 ? '+' : '';
    return `${sign}${delta.toFixed(2)} pp`;
  }

  /** Maps a raw feature name to a readable label without inventing semantics. */
  static featureLabel(name: string): string {
    return name.replace(/_/g, ' ');
  }

  static readonly scenarioOrder = ['33', '27', '24', '21', '14'];

  static sortByScenario<T extends { id: string }>(items: T[]): T[] {
    return [...items].sort(
      (a, b) =>
        ResearchDataService.scenarioOrder.indexOf(a.id) -
        ResearchDataService.scenarioOrder.indexOf(b.id),
    );
  }
}
