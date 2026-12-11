import { ChangeDetectionStrategy, Component, computed, inject } from '@angular/core';

import { ResearchDataService } from '../../core/research-data.service';
import { ExperimentScenario } from '../../core/research.models';

@Component({
  selector: 'app-findings-page',
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './findings.page.html',
  styleUrl: './findings.page.css',
})
export class FindingsPage {
  private readonly research = inject(ResearchDataService);

  protected readonly experiments = this.research.experiments;
  protected readonly dataset = this.research.dataset;
  protected readonly loading = this.research.loading;
  protected readonly error = this.research.error;

  protected readonly byId = computed(() => {
    const map = new Map<string, ExperimentScenario>();
    for (const scenario of this.experiments()?.scenarios ?? []) {
      map.set(scenario.id, scenario);
    }
    return map;
  });

  protected readonly accuracy = (id: string): number | null =>
    this.byId().get(id)?.measured?.metrics.accuracy ?? null;

  protected readonly precision = (id: string): number | null =>
    this.byId().get(id)?.measured?.metrics.precision ?? null;

  protected readonly recall = (id: string): number | null =>
    this.byId().get(id)?.measured?.metrics.recall ?? null;

  /** Accuracy lost relative to the 33-feature baseline, in percentage points. */
  protected readonly dropVsBaseline = (id: string): number | null => {
    const base = this.accuracy('33');
    const value = this.accuracy(id);
    if (base === null || value === null) {
      return null;
    }
    return (base - value) * 100;
  };

  protected readonly largestPreserved = computed(() => {
    const candidates = ['33', '27', '24', '21'];
    let best: { id: string; drop: number } | null = null;
    for (const id of candidates) {
      const drop = this.dropVsBaseline(id);
      if (drop === null) {
        continue;
      }
      if (!best || drop < best.drop) {
        best = { id, drop };
      }
    }
    return best;
  });

  protected readonly conclusions = computed(() => {
    const drop21 = this.dropVsBaseline('21');
    const drop14 = this.dropVsBaseline('14');
    const delta14 = this.byId().get('14')?.deltaTestAccuracyPercentagePoints ?? null;
    const fp14 = this.byId().get('14')?.measured?.confusionMatrix.fp ?? null;
    const fn14 = this.byId().get('14')?.measured?.confusionMatrix.fn ?? null;

    return [
      {
        title: 'Feature reduction is close to free down to 21 columns',
        body:
          'Dropping twelve of the thirty-three predictors — the first three cumulative groups, ' +
          'including the strongest correlates in the dataset — costs ' +
          (drop21 === null ? 'a negligible amount of' : `${drop21.toFixed(2)} percentage points of`) +
          ' test accuracy. The network, the loss, the optimiser and the split are identical in every configuration, ' +
          'so the difference is attributable to the input set alone.',
      },
      {
        title: 'The 14-column configuration is where the trade-off breaks',
        body:
          'The final group, which removes the time and virtual-memory summary counters, costs ' +
          (drop14 === null ? 'a large amount of' : `${drop14.toFixed(2)} percentage points of`) +
          ' test accuracy. The damage shows up on the precision side rather than the recall side: the model still ' +
          'detects most malware, but it flags many benign records as malicious.',
      },
      {
        title: 'The 14-column errors are mostly false positives',
        body:
          'In that configuration the confusion matrix holds ' +
          (fp14 === null ? 'many' : fp14.toLocaleString('en-US')) +
          ' false positives against ' +
          (fn14 === null ? 'few' : fn14.toLocaleString('en-US')) +
          ' false negatives. For a scanner deployed on real endpoints, that asymmetry is the more damaging of the two, ' +
          'because every false positive condemns legitimate software.',
      },
      {
        title: 'Correlation strength does not predict the accuracy cost',
        body:
          'The features with the strongest Pearson correlation to the target are removed first, and removing them ' +
          'costs almost nothing. If the selection had been driven purely by the correlation ranking, the experiments ' +
          'would have produced a very different — and much more expensive — feature set.',
      },
      {
        title: 'The measured results track the paper closely, with one exception',
        body:
          'For the 33, 27, 24 and 21 feature configurations the measured test accuracy sits within half a ' +
          'percentage point of the published values. The 14-feature configuration diverges by ' +
          (delta14 === null ? 'a few' : Math.abs(delta14).toFixed(2)) +
          ' percentage points, which is consistent with the seeds, the scaler and the software stack being ' +
          'undocumented in the source publication.',
      },
    ];
  });

  protected readonly limitations = computed(() => {
    const dataset = this.dataset()?.dataset;
    const identifiers = dataset?.identifierStructure;
    const leakage = dataset?.correlationLeakageCheck;

    return [
      {
        severity: 'high' as const,
        title: 'Group leakage between the splits',
        body:
          'The dataset contains ' +
          (identifiers?.uniqueIdentifiers ?? 0) +
          ' distinct hash identifiers, each repeated ' +
          (identifiers?.rowsPerIdentifierMean ?? 0).toLocaleString('en-US') +
          ' times, and every hash maps to exactly one class. A random row-level split therefore leaves ' +
          (identifiers?.randomSplitHashesShared ?? 0) +
          ' of the ' +
          (identifiers?.randomSplitHashesInTrain ?? 0) +
          ' training hashes present in the test split, and ' +
          (identifiers
            ? (identifiers.randomSplitTestRowsSharingTrainHash * 100).toFixed(1)
            : '100') +
          '% of test rows share a hash with a training row. The effective sample size is closer to ' +
          (identifiers?.uniqueIdentifiers ?? 0) +
          ' independent groups than to ' +
          (dataset?.rows ?? 0).toLocaleString('en-US') +
          ' records, so the measured accuracy is optimistic for genuinely unseen samples.',
      },
      {
        severity: 'medium' as const,
        title: 'Feature selection statistics computed before the split',
        body:
          'The correlation table is calculated on the complete dataset, so test rows influence the feature ' +
          'statistics. Recomputing it on the training rows only changes the ranking not at all ' +
          '(Spearman ' +
          (leakage?.spearmanRankCorrelation?.toFixed(3) ?? '—') +
          ') and the values by at most ' +
          (leakage?.maxAbsoluteDifference?.toFixed(4) ?? '—') +
          '. The leak is structural rather than consequential here, and the selections themselves are the ' +
          'paper\'s predefined groups, so the effect on the experiment is small — but the code should still be ' +
          'reordered so the statistic is fitted on training data only.',
      },
      {
        severity: 'medium' as const,
        title: 'Constant predictors are kept',
        body:
          (dataset?.constantColumnCount ?? 0) +
          ' of the ' +
          (dataset?.predictorCount ?? 0) +
          ' predictors are constant across all ' +
          (dataset?.rows ?? 0).toLocaleString('en-US') +
          ' rows. The notebook reports them and keeps them on purpose, because the paper\'s feature counts are ' +
          'defined over all 33 columns. They carry no information and the scaled model treats them as zeros.',
      },
      {
        severity: 'medium' as const,
        title: 'One seed, one split, no variance estimate',
        body:
          'Every configuration is trained once with random_state = 42. No confidence intervals, no repeated ' +
          'seeds and no cross-validation are reported, so small differences between neighbouring ' +
          'configurations cannot be separated from run-to-run noise.',
      },
      {
        severity: 'high' as const,
        title: 'No external or temporal validation',
        body:
          'All scores come from one balanced benchmark CSV. Nothing in this project tests other malware ' +
          'families, other operating systems, later collection periods, obfuscated samples, or live ' +
          'endpoints. The paper\'s second dataset is not replicated here either.',
      },
      {
        severity: 'low' as const,
        title: 'Balanced classes hide the operational asymmetry',
        body:
          'The dataset is exactly 50/50, so accuracy and balanced accuracy coincide and the false-positive ' +
          'cost of a real deployment — where benign traffic dominates by orders of magnitude — is not visible ' +
          'in the headline number.',
      },
      {
        severity: 'low' as const,
        title: 'Several standard artefacts were never persisted',
        body:
          'The per-epoch training and validation curves, the ROC curve coordinates, the per-scenario ' +
          'validation accuracy and the training time were printed to a console that was not saved. The ' +
          'results page states this instead of reconstructing them.',
      },
    ];
  });

  protected readonly futureWork = [
    'Repeat every configuration across several seeds and report mean ± standard deviation instead of a single run.',
    'Re-run the whole pipeline with a hash-grouped split so no identifier crosses the train/test boundary, and publish both sets of numbers side by side.',
    'Fit the correlation statistics on the training split only, and record which feature-selection strategy produced each configuration.',
    'Validate against a second dataset, a different collection period, and samples from malware families absent from this CSV.',
    'Report precision at a fixed false-positive rate, and evaluate on a class-imbalanced split that reflects real endpoint traffic.',
    'Persist the training history, the ROC coordinates and the model checkpoints so the figures are reproducible from the repository alone.',
  ];
}
