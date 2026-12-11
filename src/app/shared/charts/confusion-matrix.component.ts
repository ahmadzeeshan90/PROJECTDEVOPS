import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';

export interface HeatCell {
  value: number;
  label: string;
  tone: 'correct' | 'error';
  note: string;
}

const CELL = 132;
const GAP = 10;
const LEFT = 108;
const TOP = 44;

/**
 * Confusion-matrix heatmap.
 *
 * The cell counts span several orders of magnitude (thousands of correct
 * classifications against a handful of errors), so the colour intensity uses
 * a square-root scale. The exact counts are always printed, and the scale is
 * stated in the caption, so the visualisation never misleads.
 */
@Component({
  selector: 'app-confusion-matrix',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <figure class="matrix">
      @if (title()) {
        <figcaption class="matrix__caption">
          <span>{{ title() }}</span>
          @if (subtitle()) {
            <small>{{ subtitle() }}</small>
          }
        </figcaption>
      }

      <div class="matrix__scroll">
        <svg
          [attr.viewBox]="'0 0 ' + width + ' ' + height"
          role="img"
          [attr.aria-label]="ariaLabel()"
          class="matrix__svg"
        >
          <title>{{ ariaLabel() }}</title>
          <desc>{{ description() }}</desc>

          <text [attr.x]="left + (cell + gap) * 0.5" [attr.y]="24" text-anchor="middle" class="matrix__axis">Predicted</text>

          @for (col of columnLabels; track col) {
            <text
              [attr.x]="left + columnLabels.indexOf(col) * (cell + gap) + cell / 2"
              [attr.y]="40"
              text-anchor="middle"
              class="matrix__axis matrix__axis--col"
            >
              {{ col }}
            </text>
          }

          <text [attr.x]="18" [attr.y]="top + (cell + gap) * 0.5" class="matrix__axis"
            [attr.transform]="'rotate(-90 18 ' + (top + (cell + gap) * 0.5) + ')'" text-anchor="middle">Actual</text>

          @for (row of cells(); track row.rowLabel + row.colLabel) {
            <g>
              <rect
                [attr.x]="row.x"
                [attr.y]="row.y"
                [attr.width]="cell"
                [attr.height]="cell"
                [attr.rx]="10"
                [attr.fill]="row.fill"
                [attr.stroke]="row.tone === 'correct' ? 'rgba(52,211,153,0.42)' : 'rgba(251,113,133,0.45)'"
                stroke-width="1"
              />
              <text
                [attr.x]="row.x + cell / 2"
                [attr.y]="row.y + cell / 2 - 2"
                text-anchor="middle"
                class="matrix__value"
              >
                {{ row.value }}
              </text>
              <text
                [attr.x]="row.x + cell / 2"
                [attr.y]="row.y + cell / 2 + 18"
                text-anchor="middle"
                class="matrix__note"
              >
                {{ row.note }}
              </text>
            </g>
          }
        </svg>
      </div>

      <ul class="matrix__legend">
        <li><span class="matrix__key matrix__key--correct"></span> Correct classification</li>
        <li><span class="matrix__key matrix__key--error"></span> Misclassification</li>
      </ul>
    </figure>
  `,
  styles: `
    .matrix { margin: 0; }
    .matrix__caption { display: flex; flex-direction: column; gap: 0.15rem; margin-bottom: 0.9rem; font-size: 0.92rem; font-weight: 600; color: var(--text); }
    .matrix__caption small { font-size: 0.78rem; font-weight: 400; color: var(--text-faint); }
    .matrix__scroll { overflow-x: auto; }
    .matrix__svg { width: 100%; min-width: 300px; height: auto; }
    .matrix__axis { fill: var(--text-faint); font-size: 11px; letter-spacing: 0.1em; text-transform: uppercase; }
    .matrix__axis--col { text-transform: none; letter-spacing: 0.02em; font-size: 12px; }
    .matrix__value { fill: var(--text); font-family: var(--font-mono); font-size: 19px; font-weight: 600; }
    .matrix__note { fill: var(--text-faint); font-size: 10.5px; }
    .matrix__legend { display: flex; flex-wrap: wrap; gap: 0.4rem 1.1rem; list-style: none; margin: 0.9rem 0 0; padding: 0; font-size: 0.78rem; color: var(--text-dim); }
    .matrix__legend li { display: flex; align-items: center; gap: 0.42rem; }
    .matrix__key { width: 10px; height: 10px; border-radius: 3px; display: inline-block; }
    .matrix__key--correct { background: rgba(52, 211, 153, 0.45); border: 1px solid rgba(52, 211, 153, 0.6); }
    .matrix__key--error { background: rgba(251, 113, 133, 0.4); border: 1px solid rgba(251, 113, 133, 0.6); }
  `,
})
export class ConfusionMatrixComponent {
  readonly title = input<string>('');
  readonly subtitle = input<string>('');
  readonly counts = input.required<{ tn: number; fp: number; fn: number; tp: number }>();
  readonly columnLabels = ['benign', 'malware'];
  readonly rowLabels = ['benign', 'malware'];
  readonly ariaLabel = input<string>('Confusion matrix');
  readonly description = input<string>('');

  protected readonly cell = CELL;
  protected readonly gap = GAP;
  protected readonly left = LEFT;
  protected readonly top = TOP;

  protected readonly width = LEFT + CELL * 2 + GAP + 8;
  protected readonly height = TOP + CELL * 2 + GAP + 8;

  protected readonly cells = computed(() => {
    const c = this.counts();
    const grid: { rowLabel: string; colLabel: string; value: number; note: string; tone: 'correct' | 'error' }[] = [
      { rowLabel: 'benign', colLabel: 'benign', value: c.tn, note: 'true negative', tone: 'correct' },
      { rowLabel: 'benign', colLabel: 'malware', value: c.fp, note: 'false positive', tone: 'error' },
      { rowLabel: 'malware', colLabel: 'benign', value: c.fn, note: 'false negative', tone: 'error' },
      { rowLabel: 'malware', colLabel: 'malware', value: c.tp, note: 'true positive', tone: 'correct' },
    ];

    const max = Math.max(...grid.map((cell) => cell.value), 1);

    return grid.map((entry, index) => {
      const row = Math.floor(index / 2);
      const col = index % 2;
      const intensity = Math.sqrt(entry.value / max);
      const base = entry.tone === 'correct' ? '52, 211, 153' : '251, 113, 133';
      return {
        ...entry,
        x: LEFT + col * (CELL + GAP),
        y: TOP + row * (CELL + GAP),
        fill: `rgba(${base}, ${(0.08 + intensity * 0.5).toFixed(3)})`,
      };
    });
  });
}
