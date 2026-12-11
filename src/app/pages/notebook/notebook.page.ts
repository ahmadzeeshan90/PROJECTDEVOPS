import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';

import { ResearchDataService } from '../../core/research-data.service';
import { CodeBlockComponent } from '../../shared/code-block.component';

interface Excerpt {
  cellIndex: number;
  title: string;
  caption: string;
  code: string;
}

@Component({
  selector: 'app-notebook-page',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [CodeBlockComponent],
  templateUrl: './notebook.page.html',
  styleUrl: './notebook.page.css',
})
export class NotebookPage {
  private readonly research = inject(ResearchDataService);

  protected readonly summary = this.research.summary;
  protected readonly loading = this.research.loading;
  protected readonly error = this.research.error;

  protected readonly activeCell = signal<number>(1);

  /** The excerpt currently shown; falls back to the first one if the selection is stale. */
  protected readonly activeExcerpt = computed<Excerpt | null>(() => {
    const list = this.excerpts();
    return list.find((excerpt) => excerpt.cellIndex === this.activeCell()) ?? list[0] ?? null;
  });

  /** Cell indices worth showing, with the caption used in the UI. */
  private readonly excerptPlan: { cellIndex: number; title: string; caption: string }[] = [
    { cellIndex: 1, title: 'Imports and reproducibility seed', caption: 'Cell 1' },
    { cellIndex: 4, title: 'Data cleaning and target encoding', caption: 'Cell 4' },
    { cellIndex: 6, title: 'Correlation ranking and the paper\'s drop groups', caption: 'Cell 6' },
    { cellIndex: 8, title: 'Stratified train / validation / test split', caption: 'Cell 8' },
    { cellIndex: 9, title: 'Scaling fitted on the training split only', caption: 'Cell 9' },
    { cellIndex: 10, title: 'The paper architecture in PyTorch', caption: 'Cell 10' },
    { cellIndex: 13, title: 'Evaluation and the metric set', caption: 'Cell 13' },
    { cellIndex: 18, title: 'Side-by-side comparison with the paper', caption: 'Cell 18' },
  ];

  protected readonly excerpts = computed<Excerpt[]>(() => {
    const cells = this.summary()?.notebook.codeCells ?? [];
    return this.excerptPlan
      .map((plan) => {
        const cell = cells.find((candidate) => candidate.index === plan.cellIndex);
        return cell ? { ...plan, code: cell.source } : null;
      })
      .filter((excerpt): excerpt is Excerpt => excerpt !== null);
  });

  protected readonly stages = computed(() => {
    const notebook = this.summary()?.notebook;
    if (!notebook) {
      return [];
    }
    return notebook.stages.map((stage) => ({
      ...stage,
      kind: stage.type === 'markdown' ? 'Narrative' : 'Code',
    }));
  });

  protected readonly stats = computed(() => {
    const notebook = this.summary()?.notebook;
    if (!notebook) {
      return [];
    }
    return [
      { label: 'Total cells', value: String(notebook.cellCount), hint: 'markdown and code' },
      { label: 'Code cells', value: String(notebook.codeCellCount), hint: 'numbered 1–19 in the comments' },
      { label: 'Narrative cells', value: String(notebook.markdownCellCount), hint: 'research notes and caveats' },
      {
        label: 'Saved outputs',
        value: String(notebook.savedOutputCount),
        hint: notebook.hasSavedOutputs
          ? 'the notebook carries its executed outputs'
          : 'code only — the file was committed without execution results',
      },
    ];
  });

  protected select(index: number): void {
    this.activeCell.set(index);
  }
}
