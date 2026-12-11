import { ChangeDetectionStrategy, Component, computed, inject } from '@angular/core';

import { ResearchDataService } from '../../core/research-data.service';
import { PipelineDiagramComponent, PipelineStage } from '../../shared/pipeline-diagram.component';

@Component({
  selector: 'app-methodology-page',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [PipelineDiagramComponent],
  templateUrl: './methodology.page.html',
  styleUrl: './methodology.page.css',
})
export class MethodologyPage {
  private readonly research = inject(ResearchDataService);

  protected readonly summary = this.research.summary;
  protected readonly dataset = this.research.dataset;
  protected readonly loading = this.research.loading;
  protected readonly error = this.research.error;

  protected readonly stages = computed<PipelineStage[]>(() => {
    const dataset = this.dataset()?.dataset;
    const split = dataset?.split;
    const scenarios = this.research.features()?.scenarios ?? [];

    return [
      {
        id: 'load',
        index: '01',
        title: 'Dataset loading',
        summary: 'Read the malware CSV with pandas and confirm its shape.',
        detail: dataset
          ? `The file loads as ${dataset.rows.toLocaleString('en-US')} rows × ${dataset.columns} columns. ` +
            `The notebook then prints the shape and the first rows for a visual check.`
          : 'The file loads as a pandas DataFrame and its shape is printed.',
      },
      {
        id: 'inspect',
        index: '02',
        title: 'Data inspection',
        summary: 'Missing values, duplicates, dtypes, class balance, unique hashes.',
        detail: dataset
          ? `${dataset.missingValues} missing values, ${dataset.duplicateRows} fully duplicated rows, ` +
            `${dataset.duplicateFeatureRows} duplicated feature vectors, ` +
            `${dataset.constantColumnCount} constant predictors, and ` +
            `${dataset.identifierStructure.uniqueIdentifiers} distinct hash identifiers.`
          : 'Quality checks over missing values, duplicates, dtypes and class balance.',
      },
      {
        id: 'clean',
        index: '03',
        title: 'Data cleaning',
        summary: 'Encode the target, drop the hash identifier, report constant columns.',
        detail: dataset
          ? `The target is mapped to benign = 0 and malware = 1 and the ${dataset.identifierColumns.join(', ')} ` +
            `column is removed from the predictor matrix, leaving ${dataset.predictorCount} predictors. ` +
            `The constant columns are reported but retained, because the paper's feature counts are defined over all 33.`
          : 'The target is encoded and the identifier column is dropped.',
      },
      {
        id: 'select',
        index: '04',
        title: 'Correlation-based feature selection',
        summary: 'Pearson correlation with the target, then the paper\'s four cumulative drop groups.',
        detail:
          'Pearson correlation is computed for every predictor against the binary target. Because the target is ' +
          'binary, this coefficient is the point-biserial correlation. The four cumulative drop groups are then ' +
          'applied to produce ' +
          (scenarios.length ? scenarios.map((s) => s.featureCount).join(', ') : 'five') +
          ' feature configurations.',
      },
      {
        id: 'split',
        index: '05',
        title: 'Train / validation / test split',
        summary: '80/20 stratified split, then 20% of the training part held out for validation.',
        detail: split
          ? `${split.train.toLocaleString('en-US')} training rows, ${split.validation.toLocaleString('en-US')} validation rows ` +
            `and ${split.test.toLocaleString('en-US')} test rows, all stratified on the class label with random_state = ${split.randomState}.`
          : 'A stratified 80/20 split with a further 20% of training held out.',
      },
      {
        id: 'scale',
        index: '06',
        title: 'Feature scaling',
        summary: 'StandardScaler fitted on the training rows only.',
        detail:
          'Every predictor is numeric once the identifier and target are removed, so the only encoding needed is ' +
          'standardisation. The scaler is fitted on the training split and applied unchanged to the validation ' +
          'and test splits, which keeps the test data out of the fitted statistics.',
      },
      {
        id: 'train',
        index: '07',
        title: 'Neural network training',
        summary: 'Six 50-unit ReLU dense layers, a 2-unit softmax output, Adam, 20 epochs.',
        detail:
          'The network is built with torch.nn.Sequential as a stack of Linear and ReLU blocks. Training uses ' +
          'CrossEntropyLoss over the logits, a DataLoader with batch size 100, and Adam with a learning rate ' +
          'of 0.001. Training history is recorded in memory for the accuracy and loss plots.',
      },
      {
        id: 'evaluate',
        index: '08',
        title: 'Evaluation and export',
        summary: 'Test-set metrics, confusion matrix, ROC curve, saved artefacts.',
        detail:
          'The trained model is evaluated on the held-out test split with accuracy, precision, recall, F1 and ' +
          'ROC-AUC, and the confusion matrix and ROC curve are rendered. A state dictionary and the scaler ' +
          'parameters are written to disk for inference, and the per-scenario metrics are exported to CSV.',
      },
    ];
  });

  protected readonly hyperparameters = computed(() => {
    const training = this.summary()?.methodology.training;
    if (!training) {
      return [];
    }
    return [
      { label: 'Framework', value: training.framework },
      { label: 'Loss function', value: training.loss },
      { label: 'Optimizer', value: training.optimizer },
      { label: 'Learning rate', value: String(training.learningRate) },
      { label: 'Batch size', value: String(training.batchSize) },
      { label: 'Epochs', value: String(training.epochs) },
      { label: 'Random seed', value: String(training.randomSeed) },
      { label: 'Scoring', value: 'softmax over 2 logits' },
    ];
  });

  protected readonly metricGlossary = computed(
    () => this.summary()?.methodology.evaluationMetrics ?? [],
  );
}
