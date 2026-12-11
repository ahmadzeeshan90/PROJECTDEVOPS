import { ChangeDetectionStrategy, Component, computed, inject } from '@angular/core';

import { ResearchDataService } from '../../core/research-data.service';

@Component({
  selector: 'app-reference-page',
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './reference.page.html',
  styleUrl: './reference.page.css',
})
export class ReferencePage {
  private readonly research = inject(ResearchDataService);

  protected readonly summary = this.research.summary;
  protected readonly dataset = this.research.dataset;
  protected readonly loading = this.research.loading;
  protected readonly error = this.research.error;

  protected readonly citation = computed(() => {
    const reference = this.summary()?.reference;
    if (!reference) {
      return '';
    }
    return (
      `${reference.authors.join(', ')} (${reference.year}). ${reference.title}. ` +
      `${reference.journal}, ${reference.volume}(${reference.issue}), ${reference.articleNumber}. ` +
      `https://doi.org/${reference.doi}`
    );
  });

  protected readonly tooling = [
    { name: 'Python', role: 'Language of the research implementation' },
    { name: 'pandas / NumPy', role: 'Dataset loading, cleaning, correlation analysis' },
    { name: 'scikit-learn', role: 'Stratified splitting, scaling, metrics' },
    { name: 'PyTorch', role: 'Neural network, optimiser, training loop' },
    { name: 'matplotlib / seaborn', role: 'Class distribution, confusion matrix, loss and ROC plots' },
    { name: 'Jupyter', role: 'Notebook environment for the pipeline' },
    { name: 'Angular 19', role: 'This static research showcase' },
    { name: 'TypeScript', role: 'Strongly typed research data models' },
    { name: 'GitHub Actions', role: 'CI validation and GitHub Pages deployment' },
  ];
}
