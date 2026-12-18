# Malware Detection Using Deep Learning and Correlation-Based Feature Selection

A research showcase for a paper replication of:

> Alomari, E. S., Nuiaa, R. R., Alyasseri, Z. A. A., Mohammed, H. J., Sani, N. S., Esa, M. I., &
> Musawi, B. A. (2023). *Malware Detection Using Deep Learning and Correlation-Based Feature
> Selection*. **Symmetry**, *15*(1), 123. https://doi.org/10.3390/sym15010123

The repository contains the research implementation (a Jupyter notebook), the measured results of
the experiments, a reproducible export script, and this Angular application — a static website
that lets you explore the methodology, the data, the feature-selection configurations, the neural
network architecture and the actual measured results without opening the notebook.

**Live site:** <https://ahmad124-1.github.io/MALWARE-_-DETECTION-_-DEEP-LEARNING/>

> GitHub Pages serves project sites under a case-sensitive path, so the address above only works
> exactly as written. The footer of the site prints it as a copyable link.

---


**Live on AWS EC2:** http://ec2-15-135-70-78.ap-southeast-2.compute.amazonaws.com/ (Angular → PHP gateway → PyTorch models, MySQL prediction history). Deployed with `deploy/ec2/user-data.sh`; the server pulls new images from GHCR every 5 minutes.

## 1. Project overview

Malware is classified from Windows process-execution counters. The research question is not only
*can a network learn to tell malware apart*, but **how much of the behavioural signal is actually
required** before detection quality breaks.

The project reproduces the paper's five feature configurations — 33, 27, 24, 21 and 14 predictors —
trains the paper's dense architecture on each of them, and measures the result on a held-out test
split.

| | |
| --- | --- |
| Dataset | 100,000 rows × 35 columns, exactly balanced malware / benign |
| Predictors | 33 numerical counters (the `hash` identifier and the target are excluded) |
| Model | 6 × `Dense(50, ReLU)` + `Dense(2, Softmax)`, PyTorch |
| Training | Adam, lr 0.001, batch size 100, 20 epochs, seed 42 |
| Split | 64,000 train / 16,000 validation / 20,000 test, stratified |
| Experiments | 5 feature configurations, evaluated with accuracy, precision, recall, F1 and ROC-AUC |


## PHP API gateway

The Angular frontend reaches the Python model service only through a PHP 8.3 gateway (`gateway/`): nginx forwards `/api` to the gateway on port 8080, which validates requests, caches model metadata and forwards to Flask. Every prediction is saved in MySQL and shown on the Prediction page; phpMyAdmin is at http://localhost:8082. `docker compose up -d --build --wait` starts all services; the Flask, MySQL and phpMyAdmin ports are bound to `127.0.0.1` only. Details: [gateway/README.md](gateway/README.md).

## 2. Technology stack

**Research:** Python · pandas · NumPy · scikit-learn · PyTorch · matplotlib/seaborn · Jupyter
**Website:** Angular 19 (standalone components, signals, hash-based routing) · TypeScript · inline
SVG charts (no charting dependency) · GitHub Actions

## 3. Repository structure

```
.
├── research/
│   ├── Malware_Detection_Paper_Replication.ipynb   # the research implementation
│   └── Malware_DNN_Actual_Results.csv              # measured results of the 5 scenarios
├── scripts/
│   └── export_research_results.py                  # notebook/dataset → static JSON
├── public/
│   └── data/                                       # generated research JSON (committed)
│       ├── dataset-summary.json
│       ├── experiment-results.json
│       ├── feature-selection.json
│       └── research-summary.json
├── src/
│   ├── app/
│   │   ├── core/                                   # typed models + data service
│   │   ├── shared/                                 # design-system and chart components
│   │   └── pages/                                  # one lazy-loaded page per section
│   ├── index.html
│   ├── main.ts
│   └── styles.css                                  # global design system
├── .github/workflows/                              # CI validation + Pages deployment
├── angular.json
└── package.json
```

## 4. Dataset provenance and privacy

The malware CSV (`Malware dataset.csv`, distributed as `Malware dataset.csv.zip`) is held locally
and is **not committed to this repository and not published with the website**. The site only
carries aggregate statistics and a per-column profile computed from it — never raw records.

The original notebook reads the file with:

```python
CSV_PATH = "Malware dataset.csv"
df = pd.read_csv(CSV_PATH)
```

so place the extracted CSV next to the notebook before running it. The notebook's cleaning step
transforms the frame in place (target encoding + identifier removal) and does not write a separate
"refined" file, so no refined dataset is published either.

## 5. Inspecting the notebook

Open `research/Malware_Detection_Paper_Replication.ipynb` in Jupyter, or read it as plain text. It
contains 21 cells (19 code, 2 markdown) and **zero saved cell outputs** — the file was committed
as source only. That is why the numeric results on the website come from the results CSV rather
than from the notebook, and why the per-epoch loss/accuracy curves and the ROC curve points cannot
be shown: they were printed to a console that was never saved.

The notebook reads the CSV from its own directory, so run it with the CSV in place:

```bash
cd research
jupyter lab Malware_Detection_Paper_Replication.ipynb
```

## 6. Exporting the research data to the website

The website consumes only the four JSON files in `public/data`. They are generated by a single
reproducible script that never fabricates a value:

```bash
python -m pip install pandas numpy scikit-learn

python scripts/export_research_results.py \
  --dataset  "path/to/Malware dataset.csv" \
  --results  "research/Malware_DNN_Actual_Results.csv" \
  --notebook "research/Malware_Detection_Paper_Replication.ipynb" \
  --out      "public/data"
```

The script:

1. recomputes the dataset statistics (rows, columns, missing values, duplicates, constant columns,
   class balance, identifier structure, per-column profile);
2. validates the paper's four cumulative drop groups against the real column names and fails loudly
   if they no longer produce 33 / 27 / 24 / 21 / 14 features;
3. reads the measured metrics and confusion-matrix counts from the results CSV;
4. parses the notebook (as JSON, never executing it) for the stage list and the code excerpts;
5. writes deterministic JSON — no timestamps, no randomness.

Pass `--refined-dataset "path/to/refined.csv"` to add a before/after comparison; without it the
dataset summary records the asset as unavailable instead of inventing a comparison.

## 7. Running the website locally

Requires Node.js 20 or newer.

```bash
npm install
npm start
```

Open the URL printed by the Angular CLI (usually `http://localhost:4200`).

## 8. Production build

```bash
npm run build
```

The site is written to:

```text
dist/malware-detection-research/browser
```

For a deployment under a repository sub-path, pass the base href explicitly:

```bash
npm run build -- --base-href "/YOUR-REPOSITORY/"
```

## 9. Tests and checks

```bash
npm run typecheck   # tsc --noEmit over the whole application
npm run build       # Angular production build with strict template checking
```

There is no separate unit-test suite and no ESLint configuration in this repository, so no
`npm test` or `npm run lint` script is defined. The CI workflow runs the type check, the
production build, a JSON validity check on the four research files, and a guard that fails the
build if dataset, model or notebook artefacts are ever copied into the published output.

## 10. Deploying to GitHub Pages

The two workflows in `.github/workflows/` are already configured:

- `ci.yml` — installs, type-checks, builds, validates the research JSON and checks that no
  dataset or model artefacts are published.
- `deploy.yml` — builds with the base href set to the repository name and publishes
  `dist/malware-detection-research/browser` to GitHub Pages.

The base href is derived from `${{ github.event.repository.name }}`, so no username or repository
name is hard-coded anywhere in the project.

To enable the deployment:

1. Push the repository to GitHub.
2. Ensure **Settings → Actions → General → Workflow permissions** allows the workflows to run.
3. Watch the `CD - Deploy Angular to GitHub Pages` workflow; the site appears at
   `https://<owner>.github.io/<repository>/`.

The deploy workflow creates the repository's Pages site itself when it does not exist yet
(`POST /repos/{owner}/{repo}/pages` with `build_type: workflow`), so the only manual step is
pushing the code. If the workflow is not allowed to administer Pages, enable it once by hand via
**Settings → Pages → Source: GitHub Actions**.

The application uses the Angular **hash location strategy**, so deep links such as
`/#/results` resolve correctly on static hosting without any server rewrite rule.

`public/404.html` catches stray addresses and sends the visitor back to the site root while
keeping the requested hash route. The canonical repository path is written into that file by the
deploy workflow, so the source tree never hard-codes the repository name.

## 10a. Docker, CI/CD and Ansible automation

| Piece | File | What it does |
|---|---|---|
| Containers | `Dockerfile.frontend`, `backend/Dockerfile`, `docker-compose.yml` | Angular + Nginx frontend and Flask backend, started with one command. |
| CI + image publishing | `.github/workflows/ci.yml` | Frontend checks, backend tests, then builds and pushes both images to GHCR on `main`. |
| Pages deployment | `.github/workflows/deploy.yml` | Builds the Angular site and publishes it to GitHub Pages on `main`. |
| Configuration management | `ansible/`, `.github/workflows/ansible.yml` | Ansible configures the running containers and the workflow proves it is idempotent. |

Run the Ansible playbook locally (Docker and Python required):

```bash
docker compose up -d --build --wait
pip install ansible-core
ansible-galaxy collection install -r ansible/requirements.yml
cd ansible
ansible-playbook install_monitoring.yml   # first run installs monitoring tools
ansible-playbook install_monitoring.yml   # second run reports changed=0
```

Ansible connects to the containers through the Docker connection plugin, so no
SSH and no cloud VM are needed. The backend (Debian, Python) uses the `apt` and
`uri` modules; the frontend (Alpine, no Python) uses the `raw` module. Packages
installed this way live only until the container is rebuilt, so permanent
packages still belong in the Dockerfiles. The Ansible workflow is separate from
CI and Pages, so it can never block image publishing or the site deployment.

## 11. Published results vs locally measured results

The site keeps the two strictly separate, and the UI labels every value:

| Badge | Meaning |
| --- | --- |
| **Measured** | Produced by executing this project's training and evaluation pipeline. Stored in `research/Malware_DNN_Actual_Results.csv`. |
| **Published** | Reported in Alomari et al. (2023) and transcribed in notebook cell 16 for comparison. Never substituted for a measured value. |
| **Unavailable** | Not measured and not published. The reason is stated instead of showing a placeholder number. |

A third source exists: the site also states which figures are *derived* (for example the
trainable parameter count, computed arithmetically from the declared layer shapes).

## 12. Research limitations and evaluation caveats

The full discussion lives on the **Findings** page of the website. In short:

- **Group leakage.** The dataset holds only 100 distinct `hash` identifiers, each repeated 1,000
  times, and every hash maps to exactly one class. A random row-level split puts 100% of test rows
  in a group that training has already seen. The effective sample size is far closer to 100
  independent groups than to 100,000 records.
- **Feature-selection leakage.** The correlation table is computed on the complete dataset before
  the split. Recomputing it on the training rows only changes the ranking not at all (Spearman
  1.000) and the values by at most 0.0042, so the leak is structural rather than consequential —
  and the selections are the paper's predefined groups, not derived from that ranking.
- **Constant predictors.** 11 of the 33 predictors are constant across all rows. They are reported
  and retained, because the paper's feature counts are defined over all 33 columns.
- **Single seed.** Every configuration is trained once with `random_state = 42`. No confidence
  intervals, repeated seeds or cross-validation are reported.
- **No external validation.** Nothing here tests other malware families, other operating systems,
  later collection periods or live endpoints, and the paper's second dataset is not replicated.
- **Balanced classes.** The dataset is exactly 50/50, so the false-positive cost of a real
  deployment is invisible in the headline accuracy.
- **Missing artefacts.** The per-epoch curves, the ROC curve coordinates, the per-scenario
  validation accuracy and the training time were never persisted.

A high test accuracy on this dataset is **not** evidence of reliable detection in the wild.

## 13. Paper citation

```
Alomari, E. S., Nuiaa, R. R., Alyasseri, Z. A. A., Mohammed, H. J., Sani, N. S., Esa, M. I., &
Musawi, B. A. (2023). Malware Detection Using Deep Learning and Correlation-Based Feature
Selection. Symmetry, 15(1), 123. https://doi.org/10.3390/sym15010123
```

## 14. What the website does not do

This is a **static research showcase**. It does not run PyTorch, it does not load the trained
weights, it does not expose a prediction endpoint and it does not contact any backend. The Angular
front-end renders verified values exported from the research artefacts and nothing else.
