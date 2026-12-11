import { ChangeDetectionStrategy, Component, input } from '@angular/core';

export type MetricTone = 'default' | 'accent' | 'violet' | 'benign' | 'warn';

@Component({
  selector: 'app-metric-tile',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="stat" [class]="'stat stat--' + tone()">
      <span class="stat__label">{{ label() }}</span>
      <span class="stat__value">{{ value() }}</span>
      @if (hint()) {
        <span class="stat__hint">{{ hint() }}</span>
      }
    </div>
  `,
})
export class MetricTileComponent {
  readonly label = input.required<string>();
  readonly value = input.required<string>();
  readonly hint = input<string>('');
  readonly tone = input<MetricTone>('default');
}
