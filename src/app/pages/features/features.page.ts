import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';

import { ResearchDataService } from '../../core/research-data.service';
import { FeatureScenario } from '../../core/research.models';
import { BarChartComponent, ChartSeries } from '../../shared/charts/bar-chart.component';
import { UnavailableComponent } from '../../shared/unavailable.component';

@Component({
  selector: 'app-features-page',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [FormsModule, DecimalPipe, BarChartComponent, UnavailableComponent],
  templateUrl: './features.page.html',
  styleUrl: './features.page.css',
})
export class FeaturesPage {
  private readonly research = inject(ResearchDataService);

  protected readonly selection = this.research.features;
  protected readonly experiments = this.research.experiments;
  protected readonly loading = this.research.loading;
  protected readonly error = this.research.error;

  protected readonly activeId = signal<string>('33');
  protected readonly featureQuery = signal('');

  protected readonly scenarios = computed<FeatureScenario[]>(
    () => this.selection()?.scenarios ?? [],
  );

  protected readonly active = computed<FeatureScenario | null>(() => {
    const scenarios = this.scenarios();
    return scenarios.find((scenario) => scenario.id === this.activeId()) ?? scenarios[0] ?? null;
  });

  protected readonly measuredForActive = computed(() => {
    const id = this.active()?.id;
    return (
      this.experiments()?.scenarios.find((scenario) => scenario.id === id)?.measured ?? null
    );
  });

  protected readonly publishedForActive = computed(() => {
    const id = this.active()?.id;
    return (
      this.experiments()?.scenarios.find((scenario) => scenario.id === id)?.publishedReference ?? null
    );
  });

  /** Features of the active scenario, optionally filtered by a search term. */
  protected readonly visibleFeatures = computed(() => {
    const scenario = this.active();
    if (!scenario) {
      return [];
    }
    const query = this.featureQuery().trim().toLowerCase();
    if (!query) {
      return scenario.features;
    }
    return scenario.features.filter((feature) => feature.toLowerCase().includes(query));
  });

  /** Features that the active scenario no longer contains. */
  protected readonly droppedFeatures = computed(() => {
    const scenario = this.active();
    const baseline = this.selection()?.scenarios?.[0];
    if (!scenario || !baseline) {
      return [];
    }
    return baseline.features.filter((feature) => !scenario.features.includes(feature));
  });

  /** Pearson correlation of the active scenario's features, strongest first. */
  protected readonly correlationSeries = computed<ChartSeries[]>(() => {
    const table = this.selection()?.correlationTable ?? [];
    const top = table.slice(0, 14);
    return [
      {
        name: 'Pearson r with target',
        color: '#4cc9f0',
        values: top.map((entry) => entry.correlationWithTarget ?? 0),
      },
    ];
  });

  protected readonly correlationCategories = computed(() =>
    (this.selection()?.correlationTable ?? []).slice(0, 14).map((entry) => entry.name),
  );

  protected readonly reductionSeries = computed<ChartSeries[]>(() => {
    const scenarios = this.scenarios();
    return [
      {
        name: 'Features retained',
        color: '#8b7bf7',
        values: scenarios.map((scenario) => scenario.featureCount),
      },
    ];
  });

  protected readonly scenarioLabels = computed(() =>
    this.scenarios().map((scenario) => scenario.label.replace(' features', ' feat')),
  );

  protected select(id: string): void {
    this.activeId.set(id);
    this.featureQuery.set('');
  }

  protected formatPercent(value: number | null | undefined, digits = 2): string {
    return ResearchDataService.asPercent(value, digits) ?? '—';
  }
}
