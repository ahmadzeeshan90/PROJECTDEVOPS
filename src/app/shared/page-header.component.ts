import { ChangeDetectionStrategy, Component, input } from '@angular/core';

@Component({
  selector: 'app-page-header',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <header class="page-head">
      @if (eyebrow()) {
        <p class="page-head__eyebrow">{{ eyebrow() }}</p>
      }
      <h1>{{ title() }}</h1>
      @if (subtitle()) {
        <p class="page-head__subtitle lede">{{ subtitle() }}</p>
      }
    </header>
  `,
  styles: `
    .page-head {
      max-width: 70ch;
      margin-bottom: clamp(1.6rem, 3vw, 2.4rem);
    }

    .page-head__eyebrow {
      display: inline-flex;
      align-items: center;
      gap: 0.55rem;
      font-size: 0.7rem;
      font-weight: 700;
      letter-spacing: 0.16em;
      text-transform: uppercase;
      color: var(--accent);
      margin: 0 0 0.9rem;
    }

    .page-head__eyebrow::before {
      content: '';
      width: 20px;
      height: 1px;
      background: linear-gradient(90deg, transparent, var(--accent));
    }

    .page-head__subtitle {
      margin-bottom: 0;
    }
  `,
})
export class PageHeaderComponent {
  readonly eyebrow = input<string>('');
  readonly title = input.required<string>();
  readonly subtitle = input<string>('');
}
