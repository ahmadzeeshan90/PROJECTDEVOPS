import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';

import { ResearchDataService } from '../../core/research-data.service';
import { ExperimentScenario } from '../../core/research.models';
import { BarChartComponent, ChartSeries } from '../../shared/charts/bar-chart.component';
import { ConfusionMatrixComponent } from '../../shared/charts/confusion-matrix.component';
import { LineChartComponent, LineSeries } from '../../shared/charts/line-chart.component';
import { UnavailableComponent } from '../../shared/unavailable.component';

@Component({
  selector: 'app-results-page',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [
    BarChartComponent,
    LineChartComponent,
    ConfusionMatrixComponent,
    UnavailableComponent,
  ],
  templateUrl: './results.page.html',
  styleUrl: './results.page.css',
})
export class ResultsPage {
  private readonly research = inject(ResearchDataService);

  protected readonly experiments = this.research.experiments;
  protected readonly loading = this.research.loading;
  protected readonly error = this.research.error;

  protected readonly activeId = signal<string>('33');

  protected readonly scenarios = computed<ExperimentScenario[]>(
    () => this.experiments()?.scenarios ?? [],
  );

  protected readonly active = computed<ExperimentScenario | null>(() => {
    const scenarios = this.scenarios();
    return scenarios.find((scenario) => scenario.id === this.activeId()) ?? scenarios[0] ?? null;
  });

  protected readonly best = computed(() => {
    const withMetrics = this.scenarios().filter((scenario) => scenario.measured);
    if (!withMetrics.length) {
      return null;
    }
    return withMetrics.reduce((bestScenario, scenario) =>
      (scenario.measured!.metrics.accuracy ?? 0) > (bestScenario.measured!.metrics.accuracy ?? 0)
        ? scenario
        : bestScenario,
    );
  });

  protected readonly accuracySeries = computed<ChartSeries[]>(() => {
    const scenarios = this.scenarios();
    return [
      {
        name: 'Measured test accuracy',
        color: '#4cc9f0',
        values: scenarios.map((scenario) => (scenario.measured?.metrics.accuracy ?? 0) * 100),
      },
      {
        name: 'Published test accuracy',
        color: '#a78bfa',
        values: scenarios.map((scenario) => scenario.publishedReference?.testAccuracy ?? 0),
      },
    ];
  });

  protected readonly qualitySeries = computed<ChartSeries[]>(() => {
    const scenarios = this.scenarios();
    return [
      {
        name: 'Precision',
        color: '#4cc9f0',
        values: scenarios.map((scenario) => (scenario.measured?.metrics.precision ?? 0) * 100),
      },
      {
        name: 'Recall',
        color: '#34d399',
        values: scenarios.map((scenario) => (scenario.measured?.metrics.recall ?? 0) * 100),
      },
      {
        name: 'F1-score',
        color: '#8b7bf7',
        values: scenarios.map((scenario) => (scenario.measured?.metrics.f1 ?? 0) * 100),
      },
    ];
  });

  protected readonly aucSeries = computed<ChartSeries[]>(() => {
    const scenarios = this.scenarios();
    return [
      {
        name: 'Measured ROC-AUC',
        color: '#22d3ee',
        values: scenarios.map((scenario) => (scenario.measured?.metrics.rocAuc ?? 0) * 100),
      },
    ];
  });

  /** Feature count on the x-axis, test accuracy on the y-axis. */
  protected readonly tradeOffSeries = computed<LineSeries[]>(() => {
    const scenarios = this.scenarios();
    return [
      {
        name: 'Measured test accuracy',
        color: '#4cc9f0',
        values: scenarios.map((scenario) => (scenario.measured?.metrics.accuracy ?? 0) * 100),
      },
      {
        name: 'Published test accuracy',
        color: '#a78bfa',
        values: scenarios.map((scenario) => scenario.publishedReference?.testAccuracy ?? 0),
      },
    ];
  });

  protected readonly tradeOffLabels = computed(() =>
    this.scenarios().map((scenario) => String(scenario.featureCount)),
  );

  protected readonly categoryLabels = computed(() =>
    this.scenarios().map((scenario) => scenario.label.replace(' features', ' feat')),
  );

  protected readonly totals = computed(() => {
    const scenarios = this.scenarios();
    const measured = scenarios.filter((scenario) => scenario.measured);
    if (!measured.length) {
      return null;
    }
    const errors = measured.reduce((sum, scenario) => {
      const cm = scenario.measured!.confusionMatrix;
      return sum + cm.fp + cm.fn;
    }, 0);
    const testSize = this.experiments()?.testSplitSize ?? 0;
    return {
      scenarios: measured.length,
      errors,
      errorRate: testSize ? errors / (testSize * measured.length) : 0,
    };
  });

  protected formatPercent(value: number | null | undefined, digits = 2): string {
    return ResearchDataService.asPercent(value, digits) ?? '—';
  }

  protected formatNumber(value: number | null | undefined): string {
    return ResearchDataService.formatNumber(value);
  }
}
