import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { DecimalPipe } from '@angular/common';

import { ResearchDataService } from '../../core/research-data.service';
import { ArchitectureLayer } from '../../core/research.models';

interface DiagramLayer {
  index: number;
  type: string;
  units: string | number;
  activation: string;
  detail: string;
  isOutput: boolean;
  params: number | null;
}

@Component({
  selector: 'app-architecture-page',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [DecimalPipe],
  templateUrl: './architecture.page.html',
  styleUrl: './architecture.page.css',
})
export class ArchitecturePage {
  private readonly research = inject(ResearchDataService);

  protected readonly summary = this.research.summary;
  protected readonly loading = this.research.loading;
  protected readonly error = this.research.error;

  protected readonly scenarioId = signal<string>('33');

  protected readonly scenarioOptions = computed(() =>
    (this.research.features()?.scenarios ?? []).map((scenario) => ({
      id: scenario.id,
      label: scenario.label,
      featureCount: scenario.featureCount,
    })),
  );

  protected readonly inputSize = computed(() => {
    const options = this.scenarioOptions();
    return options.find((option) => option.id === this.scenarioId())?.featureCount ?? 33;
  });

  /**
   * The layer stack, with the input layer widened to the selected feature
   * configuration. Parameter counts are derived arithmetically from the
   * declared architecture — they are not measured values.
   */
  protected readonly layers = computed<DiagramLayer[]>(() => {
    const declared = this.summary()?.methodology.architecture.layers ?? [];
    const input = this.inputSize();

    return declared.map((layer: ArchitectureLayer) => {
      const isInput = layer.index === 1;
      const isOutput = layer.index === declared.length;
      const units = isInput ? input : (layer.units as number);

      let params: number | null = null;
      if (isInput) {
        params = input * 50 + 50;
      } else if (isOutput) {
        params = 50 * 2 + 2;
      } else {
        params = 50 * 50 + 50;
      }

      const detail = isInput
        ? `${input} input features, projected to a 50-unit ReLU layer`
        : isOutput
          ? 'Two logits, converted to a probability distribution by softmax'
          : '50 hidden units with a ReLU activation';

      return {
        index: layer.index,
        type: layer.type,
        units: isInput ? `${input} → 50` : units,
        activation: layer.activation,
        detail,
        isOutput,
        params,
      };
    });
  });

  protected readonly totalParameters = computed(() => {
    const input = this.inputSize();
    return input * 50 + 50 + 5 * (50 * 50 + 50) + 50 * 2 + 2;
  });

  protected readonly parameterDelta = computed(() => {
    const input = this.inputSize();
    const baseline = 33 * 50 + 50 + 5 * (50 * 50 + 50) + 50 * 2 + 2;
    return this.totalParameters() - baseline;
  });

  protected readonly training = computed(() => this.summary()?.methodology.training ?? null);
  protected readonly architecture = computed(() => this.summary()?.methodology.architecture ?? null);
}
