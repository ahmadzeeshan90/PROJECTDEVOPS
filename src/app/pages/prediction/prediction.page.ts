import { ChangeDetectionStrategy, Component, computed, inject, signal, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';

import { ResearchDataService } from '../../core/research-data.service';
import { ApiService, PredictionRequest, PredictionResponse, FeaturesResponse, HealthResponse, PredictionHistory, PredictionStats } from '../../core/api.service';
import { UnavailableComponent } from '../../shared/unavailable.component';
import { PageHeaderComponent } from '../../shared/page-header.component';

@Component({
  selector: 'app-prediction-page',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [CommonModule, FormsModule, UnavailableComponent, PageHeaderComponent],
  templateUrl: './prediction.page.html',
  styleUrl: './prediction.page.css',
})
export class PredictionPage implements OnInit {
  private readonly research = inject(ResearchDataService);
  private readonly api = inject(ApiService);

  protected readonly loading = signal(true);
  protected readonly error = signal<string | null>(null);
  protected readonly apiHealth = signal<HealthResponse | null>(null);
  protected readonly featuresData = signal<FeaturesResponse | null>(null);
  protected readonly selectedConfig = signal<string>('33');
  protected readonly featureInputs = signal<Record<string, number>>({});
  protected readonly predictionResult = signal<PredictionResponse | null>(null);
  protected readonly predicting = signal(false);
  protected readonly predictionError = signal<string | null>(null);
  protected readonly history = signal<PredictionHistory | null>(null);
  protected readonly historyStats = signal<PredictionStats | null>(null);
  protected readonly historyError = signal<string | null>(null);

  protected readonly scenarios = computed(() => this.research.features()?.scenarios ?? []);
  protected readonly availableConfigs = computed(() => 
    this.scenarios().map(s => s.id).filter(id => this.apiHealth()?.models_loaded?.[`${id} features`])
  );

  protected readonly loadedModelCount = computed(() => {
    const health = this.apiHealth();
    if (!health) return 0;
    return Object.keys(health.models_loaded).filter(k => health.models_loaded[k]).length;
  });

  protected readonly totalModelCount = computed(() => {
    const health = this.apiHealth();
    return health?.model_configurations.length ?? 0;
  });

  ngOnInit(): void {
    this.loadFeatures();
    this.checkApiHealth();
    this.loadHistory();
  }

  protected loadHistory(): void {
    this.api.predictionHistory(10).subscribe({
      next: (data) => {
        this.history.set(data);
        this.historyError.set(null);
      },
      error: (err) => this.historyError.set(err.message)
    });
    this.api.predictionStats().subscribe({
      next: (data) => this.historyStats.set(data),
      error: () => this.historyStats.set(null)
    });
  }

  protected countFor(label: string): number {
    return this.historyStats()?.by_prediction.find(p => p.prediction.toLowerCase() === label.toLowerCase())?.count ?? 0;
  }

  private loadFeatures(): void {
    this.api.features().subscribe({
      next: (data) => this.featuresData.set(data),
      error: (err) => this.error.set(`Failed to load features: ${err.message}`)
    });
  }

  private checkApiHealth(): void {
    this.api.health().subscribe({
      next: (data) => {
        this.apiHealth.set(data);
        this.loading.set(false);
      },
      error: (err) => {
        this.error.set('The research pages work without a server, but live prediction needs the Flask backend. On GitHub Pages it is not deployed; run the stack with Docker Compose (docker compose up) or start the backend as shown below.');
        this.loading.set(false);
      }
    });
  }

  protected readonly activeScenario = computed(() => {
    const scenarios = this.scenarios();
    return scenarios.find(s => s.id === this.selectedConfig()) ?? scenarios[0] ?? null;
  });

  protected readonly activeFeatures = computed(() => {
    const features = this.featuresData()?.configurations?.[`${this.selectedConfig()} features`];
    return features ?? this.activeScenario()?.features ?? [];
  });

  protected onConfigChange(config: string): void {
    this.selectedConfig.set(config);
    this.predictionResult.set(null);
    this.predictionError.set(null);
    this.resetFeatureInputs();
  }

  protected resetFeatureInputs(): void {
    const features = this.activeFeatures();
    const inputs: Record<string, number> = {};
    features.forEach(f => inputs[f] = 0);
    this.featureInputs.set(inputs);
  }

  protected getFeatureDescription(name: string): string {
    return this.featuresData()?.feature_descriptions?.[name] ?? name.replace(/_/g, ' ');
  }

  protected onInputChange(feature: string, event: Event): void {
    const target = event.target as HTMLInputElement;
    const num = parseFloat(target.value);
    if (!isNaN(num)) {
      this.featureInputs.update(inputs => ({ ...inputs, [feature]: num }));
    }
  }

  protected isValidInput(feature: string): boolean {
    const value = this.featureInputs()[feature];
    return value !== undefined && value !== null && !isNaN(value);
  }

  protected allInputsValid(): boolean {
    return this.activeFeatures().every(f => this.isValidInput(f));
  }

  protected submitPrediction(): void {
    if (!this.allInputsValid()) {
      this.predictionError.set('Please fill in all feature values');
      return;
    }

    this.predicting.set(true);
    this.predictionError.set(null);

    const request: PredictionRequest = {
      features: this.featureInputs(),
      configuration: this.selectedConfig()
    };

    this.api.predict(request).subscribe({
      next: (result) => {
        this.predictionResult.set(result);
        this.predicting.set(false);
        this.loadHistory();
      },
      error: (err) => {
        this.predictionError.set(err.message);
        this.predicting.set(false);
      }
    });
  }

  protected formatProbability(value: number): string {
    return (value * 100).toFixed(2) + '%';
  }

  protected getPredictionClass(): string {
    const result = this.predictionResult();
    if (!result) return '';
    return result.class_id === 1 ? 'malware' : 'benign';
  }

  protected trackByFeature(index: number, feature: string): string {
    return feature;
  }
}
