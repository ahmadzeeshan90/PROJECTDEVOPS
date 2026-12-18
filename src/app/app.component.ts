import { Component, signal } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';

interface NavItem {
  path: string;
  label: string;
  short: string;
}

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, RouterLink, RouterLinkActive],
  templateUrl: './app.component.html',
  styleUrl: './app.component.css',
})
export class AppComponent {
  readonly menuOpen = signal(false);

  readonly navItems: NavItem[] = [
    { path: '/', label: 'Overview', short: 'Overview' },
    { path: '/dataset', label: 'Dataset', short: 'Dataset' },
    { path: '/methodology', label: 'Methodology', short: 'Method' },
    { path: '/features', label: 'Feature Selection', short: 'Features' },
    { path: '/architecture', label: 'Architecture', short: 'Model' },
    { path: '/results', label: 'Results', short: 'Results' },
    { path: '/notebook', label: 'Notebook', short: 'Notebook' },
    { path: '/findings', label: 'Findings', short: 'Findings' },
    { path: '/reference', label: 'Reference', short: 'Paper' },
    { path: '/prediction', label: 'Live Prediction', short: 'Predict' },
  ];

  readonly year = new Date().getFullYear();

  /**
   * The address of this deployment, taken from the base element the build
   * injects. GitHub Pages project URLs are case sensitive, so the site shows
   * the exact address to copy instead of making the visitor retype it.
   */
  readonly canonicalUrl = document.baseURI.replace(/\/+$/, '');

  /** True on the static GitHub Pages build, false on the Docker / AWS EC2 stack. */
  readonly isGitHubPages = location.hostname.endsWith('github.io');

  toggleMenu(): void {
    this.menuOpen.update((open) => !open);
  }

  closeMenu(): void {
    this.menuOpen.set(false);
  }
}
