import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';

export interface CodeToken {
  text: string;
  kind: 'plain' | 'keyword' | 'string' | 'comment' | 'number' | 'function' | 'builtin';
}

const KEYWORDS = new Set([
  'import',
  'from',
  'as',
  'def',
  'class',
  'return',
  'if',
  'else',
  'elif',
  'for',
  'in',
  'not',
  'and',
  'or',
  'None',
  'True',
  'False',
  'print',
  'with',
  'lambda',
  'while',
  'try',
  'except',
  'pass',
  'break',
  'continue',
  'raise',
  'global',
  'assert',
  'del',
  'is',
]);

const BUILTINS = new Set([
  'len',
  'range',
  'list',
  'dict',
  'set',
  'tuple',
  'str',
  'int',
  'float',
  'bool',
  'sum',
  'max',
  'min',
  'sorted',
  'enumerate',
  'zip',
  'super',
  'isinstance',
  'getattr',
  'hasattr',
  'open',
  'abs',
  'round',
]);

const TOKEN_PATTERN =
  /(?<comment>#[^\n]*)|(?<string>'''[\s\S]*?'''|"""[\s\S]*?"""|'(?:\\.|[^'\\\n])*'|"(?:\\.|[^"\\\n])*")|(?<number>\b\d+(?:\.\d+)?\b)|(?<call>[A-Za-z_][A-Za-z0-9_]*)(?=\()|(?<word>[A-Za-z_][A-Za-z0-9_]*)/g;

/**
 * Renders a Python source excerpt with lightweight, dependency-free syntax
 * highlighting. Tokens are rendered as text nodes — no `innerHTML` is used, so
 * notebook content can never inject markup into the page.
 */
@Component({
  selector: 'app-code-block',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `<pre class="code-block" [attr.aria-label]="label() || 'Python source excerpt'"><code>@for (line of lines(); track $index) {<span class="code-line">@for (token of line; track $index) {<span [class]="'k-' + token.kind">{{ token.text }}</span>}</span>}</code></pre>`,
  styles: `
    .code-line {
      display: block;
      min-height: 1.65em;
    }

    .k-plain { color: #cfe0f5; }
    .k-keyword { color: #c4b5fd; }
    .k-string { color: #7dd3fc; }
    .k-comment { color: #5c6f8f; font-style: italic; }
    .k-number { color: #fcd34d; }
    .k-function { color: #7ee7c7; }
    .k-builtin { color: #93c5fd; }
  `,
})
export class CodeBlockComponent {
  readonly code = input.required<string>();
  readonly label = input<string>('');
  readonly caption = input<string>('');

  protected readonly lines = computed<CodeToken[][]>(() => {
    const source = this.code().replace(/\t/g, '    ');
    return source.split('\n').map((line) => this.tokenize(line));
  });

  private tokenize(line: string): CodeToken[] {
    const tokens: CodeToken[] = [];
    let cursor = 0;

    TOKEN_PATTERN.lastIndex = 0;
    let match: RegExpExecArray | null;

    while ((match = TOKEN_PATTERN.exec(line)) !== null) {
      if (match.index > cursor) {
        tokens.push({ text: line.slice(cursor, match.index), kind: 'plain' });
      }
      const groups = match.groups ?? {};
      if (groups['comment'] !== undefined) {
        tokens.push({ text: groups['comment'], kind: 'comment' });
      } else if (groups['string'] !== undefined) {
        tokens.push({ text: groups['string'], kind: 'string' });
      } else if (groups['number'] !== undefined) {
        tokens.push({ text: groups['number'], kind: 'number' });
      } else if (groups['call'] !== undefined) {
        const word = groups['call'];
        tokens.push({
          text: word,
          kind: KEYWORDS.has(word) ? 'keyword' : BUILTINS.has(word) ? 'builtin' : 'function',
        });
      } else {
        const word = groups['word'] ?? match[0];
        tokens.push({
          text: word,
          kind: KEYWORDS.has(word) ? 'keyword' : BUILTINS.has(word) ? 'builtin' : 'plain',
        });
      }
      cursor = match.index + match[0].length;
    }

    if (cursor < line.length) {
      tokens.push({ text: line.slice(cursor), kind: 'plain' });
    }

    return tokens.length ? tokens : [{ text: ' ', kind: 'plain' }];
  }
}
