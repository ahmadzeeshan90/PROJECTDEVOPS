import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';

export interface LineSeries {
  name: string;
  color: string;
  values: (number | null)[];
}

const WIDTH = 660;
const HEIGHT = 300;
const PAD = { top: 18, right: 18, bottom: 48, left: 60 };
const PLOT_W = WIDTH - PAD.left - PAD.right;
const PLOT_H = HEIGHT - PAD.top - PAD.bottom;

/**
 * Dependency-free line chart. Used for the feature-count / accuracy trade-off
 * curve and for the correlation ranking profile.
 */
@Component({
  selector: 'app-line-chart',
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

        @for (point of xTicks(); track point.index) {
          <text
            [attr.x]="point.x"
            [attr.y]="height - pad.bottom + 20"
            class="chart__axis-label"
            text-anchor="middle"
          >
            {{ point.label }}
          </text>
        }

        @for (path of paths(); track path.name) {
          <path [attr.d]="path.d" fill="none" [attr.stroke]="path.color" stroke-width="2.2"
            stroke-linecap="round" stroke-linejoin="round" />
          @for (point of path.points; track point.index) {
            <circle [attr.cx]="point.x" [attr.cy]="point.y" r="4" [attr.fill]="path.color" class="chart__dot">
              <title>{{ point.xLabel }} — {{ path.name }}: {{ point.label }}</title>
            </circle>
          }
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
    .chart { margin: 0; }
    .chart__caption { display: flex; flex-direction: column; gap: 0.15rem; margin-bottom: 0.9rem; font-size: 0.92rem; font-weight: 600; color: var(--text); }
    .chart__caption small { font-size: 0.78rem; font-weight: 400; color: var(--text-faint); }
    .chart__svg { width: 100%; height: auto; overflow: visible; }
    .chart__grid { stroke: rgba(148, 178, 255, 0.1); stroke-width: 1; }
    .chart__axis { stroke: rgba(148, 178, 255, 0.28); stroke-width: 1; }
    .chart__axis-label { fill: var(--text-faint); font-family: var(--font-mono); font-size: 10.5px; }
    .chart__dot { transition: r 140ms ease; }
    .chart__dot:hover { r: 6; }
    .chart__legend { display: flex; flex-wrap: wrap; gap: 0.35rem 1.1rem; list-style: none; margin: 0.9rem 0 0; padding: 0; font-size: 0.78rem; color: var(--text-dim); }
    .chart__legend li { display: flex; align-items: center; gap: 0.42rem; }
    .chart__swatch { width: 10px; height: 10px; border-radius: 3px; flex-shrink: 0; }
  `,
})
export class LineChartComponent {
  readonly xLabels = input.required<string[]>();
  readonly series = input.required<LineSeries[]>();
  readonly title = input<string>('');
  readonly subtitle = input<string>('');
  readonly yMax = input<number | null>(null);
  readonly yMin = input<number>(0);
  readonly valueSuffix = input<string>('');
  readonly valueDigits = input<number>(1);
  readonly ariaLabel = input<string>('Line chart');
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
      lines.push({ value, y, label: `${value.toFixed(this.valueDigits())}${this.valueSuffix()}` });
    }
    return lines;
  });

  protected readonly xTicks = computed(() => {
    const labels = this.xLabels();
    const step = PLOT_W / Math.max(labels.length - 1, 1);
    return labels.map((label, index) => ({
      index,
      label,
      x: PAD.left + step * index,
    }));
  });

  protected readonly paths = computed(() => {
    const labels = this.xLabels();
    const max = this.resolveMax();
    const min = this.yMin();
    const range = max - min || 1;
    const step = PLOT_W / Math.max(labels.length - 1, 1);

    return this.series().map((entry) => {
      const points: { x: number; y: number; index: number; xLabel: string; label: string }[] = [];
      const segments: string[] = [];

      entry.values.forEach((value, index) => {
        if (value === null || value === undefined) {
          return;
        }
        const x = PAD.left + step * index;
        const y = PAD.top + PLOT_H - (PLOT_H * (value - min)) / range;
        points.push({
          x,
          y,
          index,
          xLabel: labels[index] ?? '',
          label: `${value.toFixed(this.valueDigits())}${this.valueSuffix()}`,
        });
      });

      points.forEach((point, pointIndex) => {
        segments.push(`${pointIndex === 0 ? 'M' : 'L'} ${point.x.toFixed(2)} ${point.y.toFixed(2)}`);
      });

      return { name: entry.name, color: entry.color, points, d: segments.join(' ') };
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
        if (value !== null && value !== undefined && value > max) {
          max = value;
        }
      }
    }
    if (max <= 1) {
      return 1;
    }
    return Math.ceil(max * 10) / 10;
  }
}
