import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';

export interface DonutSegment {
  label: string;
  value: number;
  color: string;
}

const SIZE = 220;
const RADIUS = 84;
const STROKE = 26;

/** Accessible donut chart used for the class distribution. */
@Component({
  selector: 'app-donut-chart',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <figure class="donut">
      <svg
        [attr.viewBox]="'0 0 ' + size + ' ' + size"
        role="img"
        [attr.aria-label]="ariaLabel()"
        class="donut__svg"
      >
        <title>{{ ariaLabel() }}</title>
        <desc>{{ description() }}</desc>
        <circle
          [attr.cx]="size / 2"
          [attr.cy]="size / 2"
          [attr.r]="radius"
          fill="none"
          stroke="rgba(237, 237, 237, 0.08)"
          [attr.stroke-width]="stroke"
        />
        @for (arc of arcs(); track arc.label) {
          <circle
            [attr.cx]="size / 2"
            [attr.cy]="size / 2"
            [attr.r]="radius"
            fill="none"
            [attr.stroke]="arc.color"
            [attr.stroke-width]="stroke"
            [attr.stroke-dasharray]="arc.dashArray"
            [attr.stroke-dashoffset]="arc.dashOffset"
            [attr.transform]="'rotate(-90 ' + size / 2 + ' ' + size / 2 + ')'"
            stroke-linecap="butt"
            class="donut__arc"
          >
            <title>{{ arc.label }}: {{ arc.value }} ({{ arc.percent }}%)</title>
          </circle>
        }
        <text [attr.x]="size / 2" [attr.y]="size / 2 - 4" text-anchor="middle" class="donut__value">
          {{ centerValue() }}
        </text>
        <text [attr.x]="size / 2" [attr.y]="size / 2 + 16" text-anchor="middle" class="donut__caption">
          {{ centerLabel() }}
        </text>
      </svg>

      <ul class="donut__legend">
        @for (item of segments(); track item.label) {
          <li>
            <span class="donut__swatch" [style.background]="item.color"></span>
            <span class="donut__legend-label">{{ item.label }}</span>
            <span class="donut__legend-value mono">{{ item.value }}</span>
          </li>
        }
      </ul>
    </figure>
  `,
  styles: `
    .donut { margin: 0; display: flex; flex-wrap: wrap; align-items: center; gap: 1.4rem; }
    .donut__svg { width: min(220px, 100%); height: auto; flex-shrink: 0; }
    .donut__arc { transition: opacity 150ms ease; }
    .donut__arc:hover { opacity: 0.85; }
    .donut__value { fill: var(--text); font-family: var(--font-mono); font-size: 22px; font-weight: 600; }
    .donut__caption { fill: var(--text-faint); font-size: 11px; letter-spacing: 0.08em; text-transform: uppercase; }
    .donut__legend { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 0.6rem; min-width: 150px; }
    .donut__legend li { display: flex; align-items: center; gap: 0.55rem; font-size: 0.86rem; }
    .donut__swatch { width: 11px; height: 11px; border-radius: 3px; flex-shrink: 0; }
    .donut__legend-label { color: var(--text-dim); }
    .donut__legend-value { margin-left: auto; color: var(--text); }
  `,
})
export class DonutChartComponent {
  readonly segments = input.required<DonutSegment[]>();
  readonly centerValue = input<string>('');
  readonly centerLabel = input<string>('');
  readonly ariaLabel = input<string>('Donut chart');
  readonly description = input<string>('');

  protected readonly size = SIZE;
  protected readonly radius = RADIUS;
  protected readonly stroke = STROKE;

  protected readonly arcs = computed(() => {
    const total = this.segments().reduce((sum, item) => sum + item.value, 0) || 1;
    const circumference = 2 * Math.PI * this.radius;
    let offset = 0;

    return this.segments().map((item) => {
      const fraction = item.value / total;
      const length = circumference * fraction;
      const arc = {
        label: item.label,
        value: item.value,
        color: item.color,
        percent: (fraction * 100).toFixed(1),
        dashArray: `${length} ${circumference - length}`,
        dashOffset: -offset,
      };
      offset += length;
      return arc;
    });
  });
}
