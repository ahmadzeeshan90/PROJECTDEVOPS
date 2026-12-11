/**
 * TypeScript mirrors of the JSON payloads produced by
 * `scripts/export_research_results.py`.
 *
 * Every field that the research could not measure is typed as `| null` so the
 * UI is forced to render an explicit "unavailable" state instead of a
 * fabricated zero.
 */

export type ResultOrigin = 'measured' | 'published-reference' | 'unavailable';

export interface Provenance {
  description?: string;
  method?: string;
  computedOn?: string;
  note?: string;
  measuredSource?: string | null;
  measuredSourceDescription?: string | null;
  publishedSource?: string;
  publishedValuesAreNotSubstitutedForMeasuredValues?: boolean;
  publishedWithSite?: boolean;
  privacyNote?: string;
}

export interface ClassDistributionEntry {
  label: string;
  encoded: number;
  count: number;
  share: number;
}

export interface ColumnProfile {
  name: string;
  dtype: string;
  constant: boolean;
  min: number | null;
  max: number | null;
  mean: number | null;
  std: number | null;
  uniqueValues: number;
  correlationWithTarget: number | null;
  correlationWithTargetTrainOnly: number | null;
}

export interface SplitSummary {
  strategy: string;
  randomState: number;
  train: number;
  validation: number;
  test: number;
}

export interface IdentifierStructure {
  uniqueIdentifiers: number;
  rowsPerIdentifierMin: number;
  rowsPerIdentifierMax: number;
  rowsPerIdentifierMean: number;
  identifiersWithSingleClass: number;
  identifiersFullyMalware: number;
  identifiersFullyBenign: number;
  randomSplitHashesInTrain: number;
  randomSplitHashesInTest: number;
  randomSplitHashesShared: number;
  randomSplitTestRowsSharingTrainHash: number;
}

export interface CorrelationLeakageCheck {
  description: string;
  spearmanRankCorrelation: number | null;
  maxAbsoluteDifference: number | null;
  trainOnlyCorrelation: Record<string, number | null>;
}

export interface DatasetStats {
  sourceFile: string;
  rows: number;
  columns: number;
  columnNames: string[];
  targetColumn: string;
  identifierColumns: string[];
  predictorCount: number;
  predictorNames: string[];
  classDistribution: ClassDistributionEntry[];
  missingValues: number;
  missingColumns: { name: string; count: number }[];
  duplicateRows: number;
  duplicateFeatureRows: number;
  constantColumns: string[];
  constantColumnCount: number;
  columnProfiles: ColumnProfile[];
  split: SplitSummary;
  identifierStructure: IdentifierStructure;
  correlationLeakageCheck: CorrelationLeakageCheck;
}

export interface RefinedDatasetSummary {
  available: boolean;
  reason?: string;
  sourceFile?: string;
  rows?: number;
  columns?: number;
  removedRows?: number;
  removedColumns?: number;
  missingValues?: number;
  duplicateRows?: number;
}

export interface DatasetSummary {
  provenance: Provenance;
  dataset: DatasetStats;
  refinedDataset: RefinedDatasetSummary;
}

export interface FeatureScenario {
  id: string;
  label: string;
  featureCount: number;
  groupLabel: string;
  removesInThisStep: string[];
  removalRationale: string;
  cumulativelyRemoved: string[];
  features: string[];
  reductionFromBaseline: number;
  remainingShareOfBaseline: number;
}

export interface FeatureSelection {
  provenance: Provenance;
  correlationTable: ColumnProfile[];
  constantColumns: string[];
  scenarios: FeatureScenario[];
  baselineFeatureCount: number;
}

export interface MetricSet {
  accuracy: number | null;
  precision: number | null;
  recall: number | null;
  f1: number | null;
  rocAuc: number | null;
}

export interface ConfusionMatrixCounts {
  tn: number;
  fp: number;
  fn: number;
  tp: number;
}

export interface MeasuredScenario {
  id: string;
  label: string;
  featureCount: number;
  metrics: MetricSet;
  confusionMatrix: ConfusionMatrixCounts;
}

export interface PublishedReference {
  id: string;
  validationAccuracy: number;
  testAccuracy: number;
  precision: number;
  recall: number;
  f1: number;
}

export interface ExperimentScenario {
  id: string;
  label: string;
  featureCount: number;
  reductionFromBaseline: number;
  features: string[];
  measured: MeasuredScenario | null;
  publishedReference: PublishedReference | null;
  deltaTestAccuracyPercentagePoints?: number;
}

export interface UnavailableResult {
  item: string;
  reason: string;
}

export interface ExperimentResults {
  provenance: Provenance;
  testSplitSize: number;
  classLabels: string[];
  scenarios: ExperimentScenario[];
  unavailableResults: UnavailableResult[];
}

export interface ArchitectureLayer {
  index: number;
  type: string;
  units: string | number;
  activation: string;
}

export interface Methodology {
  objective: string;
  targetVariable: string;
  classMapping: Record<string, number>;
  identifierExcluded: string;
  preprocessing: string[];
  featureSelection: string;
  splitStrategy: string;
  splitSizes: { train: number; validation: number; test: number };
  architecture: {
    summary: string;
    layers: ArchitectureLayer[];
    hiddenLayers: number;
    hiddenUnits: number;
    outputUnits: number;
    outputActivation: string;
    implementation: string;
  };
  training: {
    loss: string;
    optimizer: string;
    learningRate: number;
    batchSize: number;
    epochs: number;
    randomSeed: number;
    framework: string;
    documentedInPaper: string[];
    implementationChoicesNotInPaper: string[];
  };
  evaluationMetrics: { name: string; description: string }[];
}

export interface NotebookStage {
  index: number;
  type: string;
  heading: string;
  lines: number;
}

export interface NotebookSummary {
  fileName: string;
  available: boolean;
  cellCount: number;
  codeCellCount: number;
  markdownCellCount: number;
  hasSavedOutputs: boolean;
  savedOutputCount: number;
  stages: NotebookStage[];
  codeCells: { index: number; source: string }[];
}

export interface PaperReference {
  title: string;
  authors: string[];
  journal: string;
  year: number;
  volume: string;
  issue: string;
  articleNumber: string;
  doi: string;
  doiUrl: string;
  license: string;
}

export interface ResearchSummary {
  title: string;
  subtitle: string;
  tags: string[];
  reference: PaperReference;
  methodology: Methodology;
  notebook: NotebookSummary;
  projectFacts: {
    datasetRows: number;
    datasetColumns: number;
    predictorFeatures: number;
    experiments: number;
    modelType: string;
    uniqueIdentifiers: number;
  };
}
