import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { ResearchDataService } from '../../core/research-data.service';
import { ColumnProfile } from '../../core/research.models';
import { DonutChartComponent, DonutSegment } from '../../shared/charts/donut-chart.component';
import { MetricTileComponent } from '../../shared/metric-tile.component';
import { UnavailableComponent } from '../../shared/unavailable.component';

@Component({
  selector: 'app-dataset-page',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [FormsModule, DonutChartComponent, MetricTileComponent, UnavailableComponent],
  templateUrl: './dataset.page.html',
  styleUrl: './dataset.page.css',
})
export class DatasetPage {
  private readonly research = inject(ResearchDataService);

  protected readonly dataset = this.research.dataset;
  protected readonly loading = this.research.loading;
  protected readonly error = this.research.error;

  protected readonly query = signal('');
  protected readonly filter = signal<'all' | 'constant' | 'variable' | 'correlated'>('all');

  protected readonly classSegments = computed<DonutSegment[]>(() => {
    const classes = this.dataset()?.dataset.classDistribution ?? [];
    const palette = ['#34d399', '#fb7185', '#4cc9f0', '#8b7bf7'];
    return classes.map((entry, index) => ({
      label: entry.label,
      value: entry.count,
      color: palette[index % palette.length],
    }));
  });

  protected readonly profiles = computed<ColumnProfile[]>(() => {
    const dataset = this.dataset()?.dataset;
    if (!dataset) {
      return [];
    }
    const query = this.query().trim().toLowerCase();
    const filter = this.filter();

    return dataset.columnProfiles.filter((profile) => {
      if (query && !profile.name.toLowerCase().includes(query)) {
        return false;
      }
      if (filter === 'constant') {
        return profile.constant;
      }
      if (filter === 'variable') {
        return !profile.constant;
      }
      if (filter === 'correlated') {
        const value = profile.correlationWithTarget;
        return value !== null && Math.abs(value) >= 0.1;
      }
      return true;
    });
  });

  protected readonly filteredCount = computed(() => {
    const total = this.dataset()?.dataset.columnProfiles.length ?? 0;
    return { shown: this.profiles().length, total };
  });

  protected readonly identifier = computed(() => this.dataset()?.dataset.identifierStructure ?? null);

  protected setFilter(value: 'all' | 'constant' | 'variable' | 'correlated'): void {
    this.filter.set(value);
  }

  protected formatPercent(value: number | null | undefined): string {
    return ResearchDataService.asPercent(value) ?? '—';
  }

  protected formatNumber(value: number | null | undefined): string {
    return ResearchDataService.formatNumber(value);
  }

  protected correlationLabel(value: number | null): string {
    if (value === null) {
      return 'undefined (constant)';
    }
    return value.toFixed(4);
  }
}
