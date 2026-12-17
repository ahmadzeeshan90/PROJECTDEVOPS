import { ChangeDetectionStrategy, Component, computed, inject } from '@angular/core';
import { RouterLink } from '@angular/router';

import { ResearchDataService } from '../../core/research-data.service';
import { MetricTileComponent } from '../../shared/metric-tile.component';
import { AccuracyCliffComponent } from '../../shared/charts/accuracy-cliff.component';
import { PipelineDiagramComponent, PipelineStage } from '../../shared/pipeline-diagram.component';

@Component({
  selector: 'app-overview-page',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [RouterLink, MetricTileComponent, PipelineDiagramComponent, AccuracyCliffComponent],
  templateUrl: './overview.page.html',
  styleUrl: './overview.page.css',
})
export class OverviewPage {
  private readonly research = inject(ResearchDataService);

  protected readonly summary = this.research.summary;
  protected readonly dataset = this.research.dataset;
  protected readonly features = this.research.features;
  protected readonly experiments = this.research.experiments;
  protected readonly loading = this.research.loading;
  protected readonly error = this.research.error;

  protected readonly stages = computed<PipelineStage[]>(() => {
    const dataset = this.dataset()?.dataset;
    const split = dataset?.split;
    return [
      {
        id: 'load',
        index: '01',
        title: 'Dataset loading',
        summary: 'Read the malware CSV and confirm its shape.',
        detail: dataset
          ? `${dataset.rows.toLocaleString('en-US')} rows × ${dataset.columns} columns loaded with pandas.`
          : 'The raw CSV is read with pandas.',
      },
      {
        id: 'inspect',
        index: '02',
        title: 'Data inspection',
        summary: 'Missing values, duplicates, class balance, constant columns.',
        detail: dataset
          ? `${dataset.missingValues} missing values, ${dataset.duplicateRows} duplicate rows, ` +
            `${dataset.constantColumnCount} constant predictors, ` +
            `${dataset.classDistribution.length} balanced classes.`
          : 'Quality checks on missing values, duplicates, class balance and constant columns.',
      },
      {
        id: 'preprocess',
        index: '03',
        title: 'Preprocessing',
        summary: 'Encode the target, drop the hash identifier, scale on train only.',
        detail: split
          ? `StandardScaler fitted on the ${split.train.toLocaleString('en-US')} training rows only.`
          : 'StandardScaler fitted on the training split only.',
      },
      {
        id: 'select',
        index: '04',
        title: 'Feature selection',
        summary: 'Pearson correlation plus four cumulative drop groups.',
        detail: this.features()
          ? `Produces the ${this.features()!.scenarios.map((s) => s.featureCount).join(' / ')} feature configurations.`
          : 'Produces the five feature configurations.',
      },
      {
        id: 'train',
        index: '05',
        title: 'Model training',
        summary: 'Six 50-unit ReLU dense layers with a 2-unit softmax output.',
        detail: 'Adam, learning rate 0.001, batch size 100, 20 epochs, seed 42.',
      },
      {
        id: 'evaluate',
        index: '06',
        title: 'Evaluation',
        summary: 'Accuracy, precision, recall, F1, ROC-AUC and confusion matrix.',
        detail: this.experiments()
          ? `Measured on a held-out test split of ${this.experiments()!.testSplitSize.toLocaleString('en-US')} rows.`
          : 'Measured on the held-out test split.',
      },
    ];
  });

  protected readonly facts = computed(() => {
    const summary = this.summary();
    const dataset = this.dataset()?.dataset;
    if (!summary || !dataset) {
      return [];
    }
    return [
      {
        label: 'Rows analysed',
        value: dataset.rows.toLocaleString('en-US'),
        hint: 'Original malware CSV',
        tone: 'accent' as const,
      },
      {
        label: 'Predictor features',
        value: String(dataset.predictorCount),
        hint: 'After dropping hash and target',
        tone: 'default' as const,
      },
      {
        label: 'Experiments',
        value: String(summary.projectFacts.experiments),
        hint: '33 / 27 / 24 / 21 / 14 feature sets',
        tone: 'violet' as const,
      },
      {
        label: 'Model',
        value: 'Dense DNN',
        hint: 'PyTorch, 6×50 ReLU + 2-unit softmax',
        tone: 'default' as const,
      },
    ];
  });

  protected readonly researchQuestions = [
    {
      q: 'How far can the input space be reduced before classification quality collapses?',
      a: 'The five configurations shrink the feature space from 33 down to 14 columns, removing 58% of the predictors, and the measured test accuracy is recorded for each step.',
    },
    {
      q: 'Which feature groups can be removed first without hurting detection?',
      a: 'The paper removes four cumulative groups. The first group (context-switch and CPU-time counters) costs the least accuracy; the fourth group, which removes time and virtual-memory summaries, is where the model degrades sharply.',
    },
    {
      q: 'Do the correlation ranking and the accuracy ranking agree?',
      a: 'Not exactly. The strongest Pearson correlations sit in the group that is dropped first, so the ranking alone would not predict the accuracy trade-off observed in the experiments.',
    },
    {
      q: 'Do the measured results agree with the published paper?',
      a: 'For the larger configurations they agree within a fraction of a percentage point. The 14-feature configuration diverges by roughly 3.3 percentage points, which is discussed in the findings.',
    },
  ];

  protected readonly tradeoffs = [
    {
      title: 'Feature cost',
      text: 'Fewer columns mean less memory per record, cheaper extraction, and a model that is easier to deploy inside a real scanning pipeline.',
    },
    {
      title: 'Signal cost',
      text: 'Removing a feature also removes information. The 14-feature configuration keeps the network, the loss and the optimiser identical, and still loses accuracy on the test split.',
    },
    {
      title: 'Complexity cost',
      text: 'The input layer of the network shrinks with the feature set, so the model itself becomes smaller — but the first layer is a minor part of the parameter count in this architecture.',
    },
  ];

  protected formatPercent(value: number | null | undefined): string {
    return ResearchDataService.asPercent(value) ?? '—';
  }
}
