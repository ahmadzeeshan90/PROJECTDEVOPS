import { ChangeDetectionStrategy, Component, input } from '@angular/core';

export interface PipelineStage {
  id: string;
  index: string;
  title: string;
  summary: string;
  detail: string;
}

/**
 * Schematic view of the research pipeline. It is a diagram of the *method*,
 * never a plot of measured output, and it is labelled as such wherever it is
 * rendered.
 */
@Component({
  selector: 'app-pipeline-diagram',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="pipeline" [class.pipeline--compact]="compact()">
      @for (stage of stages(); track stage.id) {
        <div class="pipeline__stage">
          <div class="pipeline__index" aria-hidden="true">{{ stage.index }}</div>
          <div class="pipeline__body">
            <h3>{{ stage.title }}</h3>
            <p class="pipeline__summary">{{ stage.summary }}</p>
            @if (!compact()) {
              <p class="pipeline__detail small muted">{{ stage.detail }}</p>
            }
          </div>
        </div>
        @if (!$last) {
          <div class="pipeline__arrow" aria-hidden="true">
            <svg viewBox="0 0 24 24" focusable="false">
              <path d="M12 4v15M6.5 13.5 12 19l5.5-5.5" fill="none" stroke="currentColor" stroke-width="1.6"
                stroke-linecap="round" stroke-linejoin="round" />
            </svg>
          </div>
        }
      }
    </div>
  `,
  styles: `
    .pipeline { display: flex; flex-direction: column; gap: 0.35rem; }

    .pipeline__stage {
      display: flex;
      gap: 0.95rem;
      align-items: flex-start;
      padding: 0.9rem 1.05rem;
      border: 1px solid var(--border);
      border-radius: var(--radius);
      background: var(--surface);
      position: relative;
      transition: border-color 160ms ease, background 160ms ease, transform 160ms ease;
    }

    .pipeline__stage:hover {
      border-color: var(--border-strong);
      background: var(--surface-2);
      transform: translateX(2px);
    }

    .pipeline__index {
      display: grid;
      place-items: center;
      width: 30px;
      height: 30px;
      flex-shrink: 0;
      border-radius: 9px;
      border: 1px solid rgba(76, 201, 240, 0.32);
      background: rgba(76, 201, 240, 0.1);
      color: var(--accent);
      font-family: var(--font-mono);
      font-size: 0.74rem;
      font-weight: 600;
    }

    .pipeline__body { min-width: 0; }
    .pipeline__body h3 { margin: 0 0 0.25rem; font-size: 0.95rem; }
    .pipeline__summary { margin: 0; font-size: 0.86rem; color: var(--text-dim); }

    .pipeline--compact .pipeline__stage { padding: 0.65rem 0.8rem; }
    .pipeline--compact .pipeline__body h3 { font-size: 0.87rem; }
    .pipeline--compact .pipeline__summary { font-size: 0.78rem; }

    .pipeline__arrow { display: grid; place-items: center; height: 22px; color: var(--border-strong); }
    .pipeline__arrow svg { width: 18px; height: 18px; }

    @media (min-width: 860px) {
      .pipeline--row {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 1rem;
      }

      .pipeline--row .pipeline__arrow {
        display: none;
      }
    }
  `,
})
export class PipelineDiagramComponent {
  readonly stages = input.required<PipelineStage[]>();
  readonly compact = input<boolean>(false);
}
