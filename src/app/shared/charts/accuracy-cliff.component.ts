import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';

import { ExperimentScenario } from '../../core/research.models';

const W = 620;
const H = 380;
const PAD = { top: 56, right: 36, bottom: 64, left: 56 };
const Y_MIN = 88;
const Y_MAX = 100;

/**
 * Hero chart: measured test accuracy against the number of input features,
 * with the published reference as hollow points. Filled dot = measured, hollow
 * dot = published, everywhere on the site.
 */
@Component({
  selector: 'app-accuracy-cliff',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <figure class="cliff">
      <figcaption class="cliff__head">
        <span class="cliff__title">Test accuracy by feature count</span>
        <span class="cliff__legend">
          <span class="dot dot--filled"></span> Measured
          <span class="dot dot--hollow"></span> Published
        </span>
      </figcaption>

      <svg [attr.viewBox]="'0 0 ' + w + ' ' + h" role="img" [attr.aria-label]="label()">
        @for (g of grid; track g) {
          <line [attr.x1]="pad.left" [attr.x2]="w - pad.right" [attr.y1]="y(g)" [attr.y2]="y(g)" class="grid" />
          <text [attr.x]="pad.left - 12" [attr.y]="y(g) + 4" class="tick" text-anchor="end">{{ g }}%</text>
        }

        @if (cliffBand(); as band) {
          <rect [attr.x]="band.x" [attr.y]="pad.top - 12" [attr.width]="band.w" [attr.height]="plotH + 12" class="band" />
        }

        @if (published().length > 1) {
          <polyline [attr.points]="polyline(published())" class="line line--pub" />
        }
        @if (measured().length > 1) {
          <polyline [attr.points]="polyline(measured())" class="line line--meas" />
        }

        @for (p of published(); track p.n) {
          <circle [attr.cx]="p.x" [attr.cy]="p.y" r="4.5" class="pt pt--pub" />
        }
        @for (p of measured(); track p.n) {
          <circle [attr.cx]="p.x" [attr.cy]="p.y" r="5" class="pt pt--meas" [class.pt--last]="p.last" />
          <text [attr.x]="p.last ? p.x - 14 : p.x" [attr.y]="p.last ? p.y + 5 : p.y - 14" class="value" [class.value--last]="p.last" [attr.text-anchor]="p.last ? 'end' : 'middle'">
            {{ p.text }}
          </text>
        }

        @for (p of measured(); track p.n) {
          <text [attr.x]="p.x" [attr.y]="h - pad.bottom + 26" class="xtick" text-anchor="middle">{{ p.n }}</text>
        }
        <text [attr.x]="pad.left" [attr.y]="h - 8" class="note">Features kept</text>
        <text [attr.x]="w - pad.right" [attr.y]="h - 8" class="note" text-anchor="end">Y axis starts at {{ yMin }}%</text>
      </svg>

      @if (drop(); as d) {
        <p class="cliff__callout">
          <strong>{{ d.to }}</strong> at {{ d.toN }} features, down <strong>{{ d.pp }} pp</strong> from {{ d.fromN }}.
          The last reduction is the one that costs accuracy.
        </p>
      }
    </figure>
  `,
  styles: `
    :host { display: block; }
    .cliff { margin: 0; }
    .cliff__head {
      display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
      gap: 0.5rem 1rem; margin-bottom: 0.5rem;
    }
    .cliff__title { font-size: 0.95rem; font-weight: 500; color: var(--text); }
    .cliff__legend { display: inline-flex; align-items: center; gap: 0.5rem; font-size: 0.8rem; color: var(--text-faint); }
    .dot { display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin-left: 0.6rem; }
    .dot:first-child { margin-left: 0; }
    .dot--filled { background: var(--accent); }
    .dot--hollow { border: 1.5px solid var(--text-dim); }
    svg { width: 100%; height: auto; display: block; overflow: visible; }
    .grid { stroke: rgba(237, 237, 237, 0.07); stroke-width: 1; }
    .tick, .xtick, .note { fill: var(--text-faint); font-family: var(--font-mono); font-size: 11px; }
    .xtick { fill: var(--text-dim); font-size: 13px; }
    .band { fill: rgba(232, 176, 75, 0.06); }
    .line { fill: none; stroke-linejoin: round; stroke-linecap: round; }
    .line--meas { stroke: var(--accent); stroke-width: 2.5; }
    .line--pub { stroke: rgba(237, 237, 237, 0.28); stroke-width: 1.5; stroke-dasharray: 4 5; }
    .pt--meas { fill: var(--accent); stroke: var(--bg); stroke-width: 2; }
    .pt--pub { fill: var(--bg); stroke: var(--text-dim); stroke-width: 1.5; }
    .value { fill: var(--text-dim); font-family: var(--font-mono); font-size: 12px; }
    .value--last { fill: var(--accent); font-size: 14px; font-weight: 500; }
    .cliff__callout { margin: 0.75rem 0 0; font-size: 0.88rem; color: var(--text-dim); }
    .cliff__callout strong { color: var(--text); font-family: var(--font-mono); font-weight: 500; }
  `,
})
export class AccuracyCliffComponent {
  readonly scenarios = input.required<ExperimentScenario[]>();

  protected readonly w = W;
  protected readonly h = H;
  protected readonly pad = PAD;
  protected readonly plotH = H - PAD.top - PAD.bottom;
  protected readonly yMin = Y_MIN;
  protected readonly grid = [88, 92, 96, 100];

  protected y(v: number): number {
    return PAD.top + (1 - (v - Y_MIN) / (Y_MAX - Y_MIN)) * this.plotH;
  }

  private x(i: number, count: number): number {
    const span = W - PAD.left - PAD.right;
    return PAD.left + 24 + (i / Math.max(count - 1, 1)) * (span - 48);
  }

  protected readonly measured = computed(() => {
    const list = this.scenarios();
    return list
      .map((s, i) => ({ s, i }))
      .filter(({ s }) => s.measured?.metrics.accuracy != null)
      .map(({ s, i }) => {
        const v = s.measured!.metrics.accuracy! * 100;
        return {
          n: s.featureCount,
          x: this.x(i, list.length),
          y: this.y(v),
          text: v.toFixed(2) + '%',
          last: i === list.length - 1,
        };
      });
  });

  protected readonly published = computed(() => {
    const list = this.scenarios();
    return list
      .map((s, i) => ({ s, i }))
      .filter(({ s }) => s.publishedReference?.testAccuracy != null)
      .map(({ s, i }) => {
        const raw = s.publishedReference!.testAccuracy;
        const v = raw <= 1 ? raw * 100 : raw;
        return { n: s.featureCount, x: this.x(i, list.length), y: this.y(v), last: false, text: '' };
      });
  });

  protected readonly cliffBand = computed(() => {
    const m = this.measured();
    if (m.length < 2) return null;
    const a = m[m.length - 2];
    const b = m[m.length - 1];
    return { x: a.x + 8, w: b.x - a.x + 40 };
  });

  protected readonly drop = computed(() => {
    const list = this.scenarios().filter((s) => s.measured?.metrics.accuracy != null);
    if (list.length < 2) return null;
    const a = list[list.length - 2];
    const b = list[list.length - 1];
    const av = a.measured!.metrics.accuracy! * 100;
    const bv = b.measured!.metrics.accuracy! * 100;
    return { to: bv.toFixed(2) + '%', toN: b.featureCount, fromN: a.featureCount, pp: (av - bv).toFixed(2) };
  });

  protected readonly label = computed(
    () =>
      'Measured test accuracy for ' +
      this.measured().map((p) => `${p.n} features: ${p.text}`).join(', '),
  );

  protected polyline(points: { x: number; y: number }[]): string {
    return points.map((p) => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(' ');
  }
}
