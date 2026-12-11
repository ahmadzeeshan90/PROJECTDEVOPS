import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';

export interface ChartSeries {
  name: string;
  color: string;
  values: number[];
}

const WIDTH = 660;
const HEIGHT = 300;
const PAD = { top: 18, right: 14, bottom: 48, left: 60 };
const PLOT_W = WIDTH - PAD.left - PAD.right;
const PLOT_H = HEIGHT - PAD.top - PAD.bottom;

/**
 * Dependency-free grouped bar chart rendered as inline SVG.
 *
 * It is intentionally small and purpose-built: the research needs a handful of
 * comparison charts, and a bespoke component keeps the bundle small and the
 * visual language consistent with the rest of the site.
 */
@Component({
  selector: 'app-bar-chart',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <figure class="chart">
      @if (title()) {
        <figcaption class="chart__caption">
          <span>{{ title() }}</span>
          @if (subtitle()) {
            <small>{{ subtitle() }}</small>
          }
        </figcaption>
      }

      <svg
        class="chart__svg"
        [attr.viewBox]="'0 0 ' + width + ' ' + height"
        preserveAspectRatio="xMidYMid meet"
        role="img"
        [attr.aria-label]="ariaLabel()"
      >
        <title>{{ title() || ariaLabel() }}</title>
        <desc>{{ description() }}</desc>

        @for (line of gridLines(); track line.value) {
          <g>
            <line
              [attr.x1]="pad.left"
              [attr.x2]="width - pad.right"
              [attr.y1]="line.y"
              [attr.y2]="line.y"
              class="chart__grid"
            />
            <text [attr.x]="pad.left - 10" [attr.y]="line.y + 4" class="chart__axis-label" text-anchor="end">
              {{ line.label }}
            </text>
          </g>
        }

        @for (group of bars(); track group.category) {
          @for (bar of group.bars; track bar.series + bar.index) {
            <rect
              [attr.x]="bar.x"
              [attr.y]="bar.y"
              [attr.width]="bar.width"
              [attr.height]="bar.height"
              [attr.rx]="3"
              [attr.fill]="bar.color"
              class="chart__bar"
            >
              <title>{{ group.category }} — {{ bar.series }}: {{ bar.valueLabel }}</title>
            </rect>
          }
          <text
            [attr.x]="group.center"
            [attr.y]="height - pad.bottom + 20"
            class="chart__axis-label"
            text-anchor="middle"
          >
            {{ group.category }}
          </text>
        }

        <line
          [attr.x1]="pad.left"
          [attr.x2]="width - pad.right"
          [attr.y1]="height - pad.bottom"
          [attr.y2]="height - pad.bottom"
          class="chart__axis"
        />
      </svg>

      <ul class="chart__legend">
        @for (item of series(); track item.name) {
          <li>
            <span class="chart__swatch" [style.background]="item.color"></span>
            {{ item.name }}
          </li>
        }
      </ul>
    </figure>
  `,
  styles: `
    .chart {
      margin: 0;
    }

    .chart__caption {
      display: flex;
      flex-direction: column;
      gap: 0.15rem;
      margin-bottom: 0.9rem;
      font-size: 0.92rem;
      font-weight: 600;
      color: var(--text);
    }

    .chart__caption small {
      font-size: 0.78rem;
      font-weight: 400;
      color: var(--text-faint);
    }

    .chart__svg {
      width: 100%;
      height: auto;
      overflow: visible;
    }

    .chart__grid {
      stroke: rgba(148, 178, 255, 0.1);
      stroke-width: 1;
    }

    .chart__axis {
      stroke: rgba(148, 178, 255, 0.28);
      stroke-width: 1;
    }

    .chart__axis-label {
      fill: var(--text-faint);
      font-family: var(--font-mono);
      font-size: 10.5px;
    }

    .chart__bar {
      transition: opacity 150ms ease;
    }

    .chart__bar:hover {
      opacity: 0.82;
    }

    .chart__legend {
      display: flex;
      flex-wrap: wrap;
      gap: 0.35rem 1.1rem;
      list-style: none;
      margin: 0.9rem 0 0;
      padding: 0;
      font-size: 0.78rem;
      color: var(--text-dim);
    }

    .chart__legend li {
      display: flex;
      align-items: center;
      gap: 0.42rem;
    }

    .chart__swatch {
      width: 10px;
      height: 10px;
      border-radius: 3px;
      flex-shrink: 0;
    }
  `,
})
export class BarChartComponent {
  readonly categories = input.required<string[]>();
  readonly series = input.required<ChartSeries[]>();
  readonly title = input<string>('');
  readonly subtitle = input<string>('');
  readonly yMax = input<number | null>(null);
  readonly yMin = input<number>(0);
  readonly valueSuffix = input<string>('');
  readonly valueDigits = input<number>(1);
  readonly ariaLabel = input<string>('Bar chart');
  readonly description = input<string>('');

  protected readonly width = WIDTH;
  protected readonly height = HEIGHT;
  protected readonly pad = PAD;

  protected readonly gridLines = computed(() => {
    const max = this.resolveMax();
    const min = this.yMin();
    const steps = 4;
    const range = max - min || 1;
    const lines: { value: number; y: number; label: string }[] = [];
    for (let index = 0; index <= steps; index += 1) {
      const value = min + (range * index) / steps;
      const y = PAD.top + PLOT_H - (PLOT_H * (value - min)) / range;
      lines.push({ value, y, label: this.format(value) });
    }
    return lines;
  });

  protected readonly bars = computed(() => {
    const categories = this.categories();
    const series = this.series();
    const max = this.resolveMax();
    const min = this.yMin();
    const range = max - min || 1;

    const slot = PLOT_W / Math.max(categories.length, 1);
    const groupPad = slot * 0.18;
    const inner = slot - groupPad * 2;
    const barWidth = Math.max((inner / Math.max(series.length, 1)) * 0.78, 3);

    return categories.map((category, categoryIndex) => {
      const groupLeft = PAD.left + slot * categoryIndex + groupPad;
      const barItems = series.map((entry, seriesIndex) => {
        const value = entry.values[categoryIndex] ?? 0;
        const height = (PLOT_H * (value - min)) / range;
        return {
          series: entry.name,
          index: seriesIndex,
          color: entry.color,
          value,
          valueLabel: this.format(value),
          x: groupLeft + seriesIndex * (inner / Math.max(series.length, 1)) + (inner / Math.max(series.length, 1) - barWidth) / 2,
          y: PAD.top + PLOT_H - height,
          width: barWidth,
          height: Math.max(height, 0),
        };
      });
      return {
        category,
        center: PAD.left + slot * categoryIndex + slot / 2,
        bars: barItems,
      };
    });
  });

  private resolveMax(): number {
    const explicit = this.yMax();
    if (explicit !== null) {
      return explicit;
    }
    let max = 0;
    for (const entry of this.series()) {
      for (const value of entry.values) {
        if (value > max) {
          max = value;
        }
      }
    }
    if (max <= 1) {
      return 1;
    }
    return Math.ceil(max * 10) / 10;
  }

  private format(value: number): string {
    return `${value.toFixed(this.valueDigits())}${this.valueSuffix()}`;
  }
}
