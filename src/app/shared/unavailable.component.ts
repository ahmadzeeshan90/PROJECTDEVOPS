import { ChangeDetectionStrategy, Component, input } from '@angular/core';

/**
 * Shown whenever a research result is genuinely unavailable. The site never
 * substitutes a zero or a placeholder number for a missing measurement.
 */
@Component({
  selector: 'app-unavailable',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="unavailable" role="note">
      <div class="unavailable__head">
        <span class="badge badge--unavailable"><span class="badge__dot"></span> Unavailable</span>
        <strong>{{ title() }}</strong>
      </div>
      <p>{{ reason() }}</p>
    </div>
  `,
  styles: `
    .unavailable {
      border: 1px dashed rgba(251, 191, 36, 0.35);
      border-radius: var(--radius);
      background: rgba(251, 191, 36, 0.045);
      padding: 1rem 1.15rem;
    }

    .unavailable__head {
      display: flex;
      align-items: center;
      gap: 0.7rem;
      flex-wrap: wrap;
      margin-bottom: 0.5rem;
    }

    .unavailable__head strong {
      font-size: 0.94rem;
    }

    .unavailable p {
      margin: 0;
      font-size: 0.87rem;
      color: var(--text-dim);
    }
  `,
})
export class UnavailableComponent {
  readonly title = input.required<string>();
  readonly reason = input.required<string>();
}
