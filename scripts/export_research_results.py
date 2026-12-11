#!/usr/bin/env python3
"""Export verified research data for the Angular research showcase.

This script is the single bridge between the Python research artefacts (the
Jupyter notebook, the malware dataset and the measured results file) and the
static JSON consumed by the Angular front-end.

Design rules
------------
1. It never fabricates a value. Anything that cannot be measured from the
   supplied files is emitted as ``null`` / ``available: false`` together with a
   human readable reason.
2. It never substitutes a published paper value for a locally missing result.
   Published reference numbers live in their own ``publishedReference`` block
   and are always labelled as such.
3. Output is deterministic: no timestamps, no randomness, no dict ordering
   surprises. Re-running the script on the same inputs produces byte identical
   JSON.

Usage
-----
    python scripts/export_research_results.py \
        --dataset "path/to/Malware dataset.csv" \
        --results  "path/to/Malware_DNN_Actual_Results.csv" \
        --notebook "path/to/Malware_Detection_Paper_Replication.ipynb" \
        --out      "public/data"

``--refined-dataset`` is optional. When a cleaned/refined dataset file is
supplied the script additionally emits a before/after comparison. When it is
absent the dataset summary records the asset as unavailable instead of
inventing a comparison.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from typing import Any

try:
    import numpy as np
    import pandas as pd
except ImportError as exc:  # pragma: no cover - dependency guidance
    raise SystemExit(
        "This export script needs pandas and numpy:\n"
        "    python -m pip install pandas numpy"
    ) from exc


SEED = 42
TARGET = "classification"
IDENTIFIER = "hash"
LABEL_TO_CODE = {"benign": 0, "malware": 1}

# ---------------------------------------------------------------------------
# Paper feature groups, transcribed from cell 6 of
# Malware_Detection_Paper_Replication.ipynb. They are *cumulative* drop groups:
# each scenario removes the previous group's columns plus its own additions.
# The script validates every name against the real dataset columns and fails
# loudly on a mismatch, so a stale transcription can never reach the website.
# ---------------------------------------------------------------------------
DROP_GROUPS: list[dict[str, Any]] = [
    {
        "group": "G1",
        "removes": [
            "vm_truncate_count",
            "shared_vm",
            "exec_vm",
            "nvcsw",
            "maj_flt",
            "utime",
        ],
        "removalRationale": "Paper group 1: context-switch and CPU-time counters.",
    },
    {
        "group": "G2",
        "removes": ["static_prio", "map_count", "end_data"],
        "removalRationale": "Paper group 2: scheduling priority and memory-mapping counters.",
    },
    {
        "group": "G3",
        "removes": ["nivcsw", "fs_excl_counter", "reserved_vm"],
        "removalRationale": "Paper group 3: involuntary context switches, filesystem counters, reserved pages.",
    },
    {
        "group": "G4",
        "removes": [
            "mm_users",
            "state",
            "total_vm",
            "free_area_cache",
            "stime",
            "gtime",
            "millisecond",
        ],
        "removalRationale": "Paper group 4: user/session, time and virtual-memory summary counters.",
    },
]

SCENARIO_ORDER = ["33", "27", "24", "21", "14"]


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def rounded(value: Any, digits: int = 10) -> Any:
    """Round floats for stable JSON output, preserving ``None``."""
    if value is None:
        return None
    if isinstance(value, (np.floating, float)):
        if math.isnan(float(value)) or math.isinf(float(value)):
            return None
        return round(float(value), digits)
    if isinstance(value, (np.integer, int)):
        return int(value)
    return value


def write_json(path: str, payload: dict[str, Any]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(payload, handle, indent=2, ensure_ascii=False, sort_keys=False)
        handle.write("\n")
    print(f"wrote {path}")


def strip_accents(text: str) -> str:
    return (
        text.replace("‑", "-")
        .replace("–", "-")
        .replace("—", "-")
        .replace("’", "'")
    )


# ---------------------------------------------------------------------------
# notebook parsing (read-only, no execution)
# ---------------------------------------------------------------------------
def parse_notebook(path: str) -> dict[str, Any]:
    """Extract stage titles, code excerpts and declared hyperparameters.

    The notebook is read as JSON only. It is never executed, so the export is
    fast, deterministic and safe.
    """
    if not os.path.exists(path):
        return {"available": False, "reason": f"Notebook not found at {path}"}

    with open(path, "r", encoding="utf-8") as handle:
        nb = json.load(handle)

    cells = nb.get("cells", [])
    stages: list[dict[str, Any]] = []
    code_cells: list[dict[str, Any]] = []
    saved_outputs = 0

    for index, cell in enumerate(cells):
        source = "".join(cell.get("source", []))
        outputs = cell.get("outputs", []) or []
        saved_outputs += len(outputs)
        if cell.get("cell_type") == "code":
            code_cells.append(
                {
                    "index": index,
                    "source": strip_accents(source).strip(),
                    "hasSavedOutput": bool(outputs),
                }
            )
        heading = ""
        for line in source.splitlines():
            stripped = line.strip()
            if stripped.startswith("#"):
                heading = stripped.lstrip("#").strip()
                break
        stages.append(
            {
                "index": index,
                "type": cell.get("cell_type"),
                "heading": heading,
                "lines": len(source.splitlines()),
            }
        )

    return {
        "available": True,
        "fileName": os.path.basename(path),
        "cellCount": len(cells),
        "codeCellCount": sum(1 for c in cells if c.get("cell_type") == "code"),
        "markdownCellCount": sum(1 for c in cells if c.get("cell_type") == "markdown"),
        "savedOutputCount": saved_outputs,
        "hasSavedOutputs": saved_outputs > 0,
        "stages": stages,
        "codeCells": code_cells,
    }


# ---------------------------------------------------------------------------
# dataset analysis
# ---------------------------------------------------------------------------
def analyse_dataset(csv_path: str) -> dict[str, Any]:
    df = pd.read_csv(csv_path)
    rows, columns = df.shape

    if TARGET not in df.columns:
        raise SystemExit(f"Target column {TARGET!r} missing from {csv_path}")
    if IDENTIFIER not in df.columns:
        raise SystemExit(f"Identifier column {IDENTIFIER!r} missing from {csv_path}")

    raw_labels = df[TARGET].value_counts(dropna=False)
    unknown = set(raw_labels.index.astype(str)) - set(LABEL_TO_CODE)
    if unknown:
        raise SystemExit(f"Unexpected target labels: {sorted(unknown)}")

    y = df[TARGET].map(LABEL_TO_CODE).astype(int)
    X = df.drop(columns=[IDENTIFIER, TARGET])

    # --- class distribution -------------------------------------------------
    class_distribution = [
        {
            "label": str(label),
            "encoded": LABEL_TO_CODE[str(label)],
            "count": int(count),
            "share": rounded(count / rows),
        }
        for label, count in raw_labels.items()
    ]

    # --- constant columns ---------------------------------------------------
    constant_columns = [
        c for c in X.columns if X[c].nunique(dropna=False) <= 1
    ]

    # --- correlation with the target ---------------------------------------
    full_corr = (
        X.join(y)
        .corr(numeric_only=True)[TARGET]
        .drop(TARGET)
    )

    # --- leakage-controlled correlation (training rows only) ---------------
    from sklearn.model_selection import train_test_split

    indices = np.arange(rows)
    train_idx, test_idx = train_test_split(
        indices, test_size=0.20, stratify=y.to_numpy(), random_state=SEED
    )
    train_idx, val_idx = train_test_split(
        train_idx, test_size=0.20, stratify=y.to_numpy()[train_idx], random_state=SEED
    )
    train_only_corr = (
        X.iloc[train_idx]
        .join(y.iloc[train_idx])
        .corr(numeric_only=True)[TARGET]
        .drop(TARGET)
    )

    comparable = pd.DataFrame(
        {"full": full_corr, "trainOnly": train_only_corr}
    ).dropna()
    spearman = float(comparable["full"].corr(comparable["trainOnly"], method="spearman"))
    max_abs_delta = float((comparable["full"] - comparable["trainOnly"]).abs().max())

    # --- identifier grouping ----------------------------------------------
    id_frame = pd.DataFrame({"id": df[IDENTIFIER], "y": y.to_numpy()})
    id_profile = id_frame.groupby("id")["y"].agg(["size", "nunique"])
    train_hashes = set(df[IDENTIFIER].iloc[train_idx])
    test_hashes = set(df[IDENTIFIER].iloc[test_idx])
    test_rows_sharing_train_hash = float(
        df[IDENTIFIER].iloc[test_idx].isin(train_hashes).mean()
    )

    # --- per column profile -------------------------------------------------
    column_profiles: list[dict[str, Any]] = []
    for column in X.columns:
        series = X[column]
        is_constant = column in constant_columns
        column_profiles.append(
            {
                "name": column,
                "dtype": str(series.dtype),
                "constant": is_constant,
                "min": rounded(series.min()),
                "max": rounded(series.max()),
                "mean": rounded(series.mean(), 6),
                "std": rounded(series.std(), 6),
                "uniqueValues": int(series.nunique(dropna=False)),
                "correlationWithTarget": rounded(full_corr.get(column)),
                "correlationWithTargetTrainOnly": rounded(train_only_corr.get(column)),
            }
        )

    return {
        "sourceFile": os.path.basename(csv_path),
        "rows": int(rows),
        "columns": int(columns),
        "columnNames": list(df.columns),
        "targetColumn": TARGET,
        "identifierColumns": [IDENTIFIER],
        "predictorCount": int(X.shape[1]),
        "predictorNames": list(X.columns),
        "classDistribution": class_distribution,
        "missingValues": int(df.isna().sum().sum()),
        "missingColumns": [
            {"name": c, "count": int(n)}
            for c, n in df.isna().sum().items()
            if n > 0
        ],
        "duplicateRows": int(df.duplicated().sum()),
        "duplicateFeatureRows": int(X.duplicated().sum()),
        "constantColumns": constant_columns,
        "constantColumnCount": len(constant_columns),
        "columnProfiles": column_profiles,
        "split": {
            "strategy": "80/20 stratified train-test, then 20% of train held out for validation",
            "randomState": SEED,
            "train": int(len(train_idx)),
            "validation": int(len(val_idx)),
            "test": int(len(test_idx)),
        },
        "identifierStructure": {
            "uniqueIdentifiers": int(df[IDENTIFIER].nunique()),
            "rowsPerIdentifierMin": int(id_profile["size"].min()),
            "rowsPerIdentifierMax": int(id_profile["size"].max()),
            "rowsPerIdentifierMean": rounded(id_profile["size"].mean(), 4),
            "identifiersWithSingleClass": int((id_profile["nunique"] == 1).sum()),
            "identifiersFullyMalware": int(
                (id_frame.groupby("id")["y"].max() == 1).sum()
            ),
            "identifiersFullyBenign": int(
                (id_frame.groupby("id")["y"].min() == 0).sum()
            ),
            "randomSplitHashesInTrain": len(train_hashes),
            "randomSplitHashesInTest": len(test_hashes),
            "randomSplitHashesShared": len(train_hashes & test_hashes),
            "randomSplitTestRowsSharingTrainHash": rounded(
                test_rows_sharing_train_hash
            ),
        },
        "correlationLeakageCheck": {
            "description": (
                "The notebook computes the Pearson correlation table on the complete "
                "dataset before the train/test split. This block recomputes the same "
                "correlations on the training rows only to quantify the difference."
            ),
            "spearmanRankCorrelation": rounded(spearman, 6),
            "maxAbsoluteDifference": rounded(max_abs_delta, 6),
            "trainOnlyCorrelation": {
                k: rounded(v) for k, v in train_only_corr.dropna().items()
            },
        },
    }


# ---------------------------------------------------------------------------
# feature selection scenarios
# ---------------------------------------------------------------------------
def build_scenarios(predictor_names: list[str]) -> list[dict[str, Any]]:
    scenarios: list[dict[str, Any]] = []
    cumulative: list[str] = []
    baseline = len(predictor_names)

    for index, size in enumerate(SCENARIO_ORDER):
        if index == 0:
            removed_now: list[str] = []
            group_label = "Baseline"
            rationale = "All predictor columns except the identifier and the target."
        else:
            group = DROP_GROUPS[index - 1]
            removed_now = list(group["removes"])
            group_label = group["group"]
            rationale = group["removalRationale"]
            cumulative = cumulative + removed_now

        features = [c for c in predictor_names if c not in cumulative]
        if len(features) != int(size):
            raise SystemExit(
                f"Scenario {size}: computed {len(features)} features but the "
                f"notebook declares {size}. Check DROP_GROUPS against the dataset."
            )

        scenarios.append(
            {
                "id": size,
                "label": f"{size} features",
                "featureCount": len(features),
                "groupLabel": group_label,
                "removesInThisStep": removed_now,
                "removalRationale": rationale,
                "cumulativelyRemoved": list(cumulative),
                "features": features,
                "reductionFromBaseline": rounded(
                    (baseline - len(features)) / baseline, 6
                ),
                "remainingShareOfBaseline": rounded(len(features) / baseline, 6),
            }
        )

    return scenarios


# ---------------------------------------------------------------------------
# measured experiment results
# ---------------------------------------------------------------------------
def load_results(results_path: str) -> dict[str, Any]:
    if not os.path.exists(results_path):
        return {
            "available": False,
            "reason": f"Measured results file not found at {results_path}",
            "scenarios": [],
        }

    results = pd.read_csv(results_path)
    required = {
        "Scenario",
        "Features",
        "Accuracy",
        "Precision",
        "Recall",
        "F1",
        "ROC_AUC",
        "TN",
        "FP",
        "FN",
        "TP",
    }
    missing = required - set(results.columns)
    if missing:
        return {
            "available": False,
            "reason": f"Results file is missing columns: {sorted(missing)}",
            "scenarios": [],
        }

    rows: list[dict[str, Any]] = []
    for _, record in results.iterrows():
        label = str(record["Scenario"])
        size = str(int(record["Features"]))
        rows.append(
            {
                "id": size,
                "label": label,
                "featureCount": int(record["Features"]),
                "metrics": {
                    "accuracy": rounded(record["Accuracy"]),
                    "precision": rounded(record["Precision"]),
                    "recall": rounded(record["Recall"]),
                    "f1": rounded(record["F1"]),
                    "rocAuc": rounded(record["ROC_AUC"]),
                },
                "confusionMatrix": {
                    "tn": int(record["TN"]),
                    "fp": int(record["FP"]),
                    "fn": int(record["FN"]),
                    "tp": int(record["TP"]),
                },
            }
        )

    return {
        "available": True,
        "sourceFile": os.path.basename(results_path),
        "scenarios": rows,
    }


# ---------------------------------------------------------------------------
# published reference values (from notebook cell 16, which transcribes the paper)
# ---------------------------------------------------------------------------
PUBLISHED_REFERENCE = [
    {
        "id": "33",
        "validationAccuracy": 99.99,
        "testAccuracy": 100.0,
        "precision": 100.0,
        "recall": 100.0,
        "f1": 100.0,
    },
    {
        "id": "27",
        "validationAccuracy": 99.92,
        "testAccuracy": 99.54,
        "precision": 100.0,
        "recall": 100.0,
        "f1": 100.0,
    },
    {
        "id": "24",
        "validationAccuracy": 99.95,
        "testAccuracy": 99.91,
        "precision": 99.9,
        "recall": 99.9,
        "f1": 99.9,
    },
    {
        "id": "21",
        "validationAccuracy": 99.75,
        "testAccuracy": 99.79,
        "precision": 99.8,
        "recall": 99.8,
        "f1": 99.8,
    },
    {
        "id": "14",
        "validationAccuracy": 94.15,
        "testAccuracy": 93.79,
        "precision": 93.9,
        "recall": 93.8,
        "f1": 93.8,
    },
]


def build_experiment_results(
    results: dict[str, Any], scenarios: list[dict[str, Any]]
) -> dict[str, Any]:
    by_id = {s["id"]: s for s in scenarios}
    measured_by_id = {s["id"]: s for s in results.get("scenarios", [])}
    published_by_id = {p["id"]: p for p in PUBLISHED_REFERENCE}

    merged: list[dict[str, Any]] = []
    for scenario_id in SCENARIO_ORDER:
        scenario = by_id[scenario_id]
        measured = measured_by_id.get(scenario_id)
        published = published_by_id.get(scenario_id)
        entry = {
            "id": scenario_id,
            "label": scenario["label"],
            "featureCount": scenario["featureCount"],
            "reductionFromBaseline": scenario["reductionFromBaseline"],
            "features": scenario["features"],
            "measured": measured,
            "publishedReference": published,
        }
        if measured and published:
            entry["deltaTestAccuracyPercentagePoints"] = rounded(
                (measured["metrics"]["accuracy"] * 100.0) - published["testAccuracy"], 4
            )
        merged.append(entry)

    return {
        "provenance": {
            "measuredSource": (
                results.get("sourceFile")
                if results.get("available")
                else None
            ),
            "measuredSourceDescription": (
                "Locally measured results file produced by executing the notebook "
                "training and evaluation pipeline. Contains accuracy, precision, "
                "recall, F1, ROC-AUC and the raw confusion-matrix counts for the "
                "20,000-row held-out test split."
                if results.get("available")
                else results.get("reason")
            ),
            "publishedSource": (
                "Alomari et al. (2023), Symmetry 15(1), 123 - values transcribed "
                "in notebook cell 16 for side-by-side comparison."
            ),
            "publishedValuesAreNotSubstitutedForMeasuredValues": True,
        },
        "testSplitSize": 20000,
        "classLabels": ["benign", "malware"],
        "scenarios": merged,
        "unavailableResults": [
            {
                "item": "Training / validation loss and accuracy curves per epoch",
                "reason": (
                    "The notebook stores the training history in the in-memory "
                    "'history' dict but never writes it to disk, and the notebook "
                    "was saved without cell outputs, so no per-epoch series can be "
                    "reconstructed."
                ),
            },
            {
                "item": "ROC curve points (false-positive / true-positive rate pairs)",
                "reason": (
                    "Only the scalar ROC-AUC was exported. The curve coordinates "
                    "were not persisted, so drawing a ROC curve would require "
                    "inventing points. The ROC-AUC values are shown instead."
                ),
            },
            {
                "item": "Per-scenario validation accuracy",
                "reason": (
                    "The results file records test-set metrics only; validation "
                    "accuracy was printed to the notebook console and not exported."
                ),
            },
            {
                "item": "Training wall-clock time per scenario",
                "reason": "The notebook does not time the training loop.",
            },
        ],
    }


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True, help="Path to 'Malware dataset.csv'")
    parser.add_argument("--results", required=True, help="Path to the measured results CSV")
    parser.add_argument("--notebook", required=True, help="Path to the research notebook")
    parser.add_argument(
        "--refined-dataset",
        default=None,
        help="Optional path to a cleaned/refined dataset for a before/after comparison",
    )
    parser.add_argument("--out", required=True, help="Output directory for the JSON files")
    args = parser.parse_args()

    dataset = analyse_dataset(args.dataset)
    scenarios = build_scenarios(dataset["predictorNames"])
    results = load_results(args.results)
    notebook = parse_notebook(args.notebook)

    # ---- dataset-summary.json --------------------------------------------
    refined: dict[str, Any] = {
        "available": False,
        "reason": (
            "No refined/cleaned dataset file was supplied to the export script. "
            "The original dataset is analysed in place; the notebook's cleaning "
            "step only encodes the target and drops the identifier column, so it "
            "does not produce a separate on-disk dataset."
        ),
    }
    if args.refined_dataset and os.path.exists(args.refined_dataset):
        refined_df = pd.read_csv(args.refined_dataset)
        refined = {
            "available": True,
            "sourceFile": os.path.basename(args.refined_dataset),
            "rows": int(refined_df.shape[0]),
            "columns": int(refined_df.shape[1]),
            "removedRows": dataset["rows"] - int(refined_df.shape[0]),
            "removedColumns": dataset["columns"] - int(refined_df.shape[1]),
            "missingValues": int(refined_df.isna().sum().sum()),
            "duplicateRows": int(refined_df.duplicated().sum()),
        }

    dataset_summary = {
        "provenance": {
            "description": (
                "Statistics computed directly from the project's malware CSV by "
                "scripts/export_research_results.py. No raw records are published "
                "with the website."
            ),
            "publishedWithSite": False,
            "privacyNote": (
                "The dataset is not redistributed with the website. Only aggregate "
                "statistics and per-column profiles are published."
            ),
        },
        "dataset": dataset,
        "refinedDataset": refined,
    }
    write_json(os.path.join(args.out, "dataset-summary.json"), dataset_summary)

    # ---- feature-selection.json ------------------------------------------
    correlation_rows = [
        profile
        for profile in dataset["columnProfiles"]
        if profile["correlationWithTarget"] is not None
    ]
    correlation_rows.sort(
        key=lambda p: abs(p["correlationWithTarget"]), reverse=True
    )
    feature_selection = {
        "provenance": {
            "method": "Pearson correlation (point-biserial for a binary target)",
            "computedOn": (
                "the complete dataset, before the train/test split, exactly as "
                "written in notebook cell 6"
            ),
            "note": (
                "The five scenarios are the paper's predefined cumulative drop "
                "groups, not sets derived from this correlation ranking. The table "
                "is reproduced for interpretation and for the decision matrix that "
                "the notebook renders."
            ),
        },
        "correlationTable": correlation_rows,
        "constantColumns": dataset["constantColumns"],
        "scenarios": scenarios,
        "baselineFeatureCount": len(dataset["predictorNames"]),
    }
    write_json(os.path.join(args.out, "feature-selection.json"), feature_selection)

    # ---- experiment-results.json -----------------------------------------
    experiment_results = build_experiment_results(results, scenarios)
    write_json(
        os.path.join(args.out, "experiment-results.json"), experiment_results
    )

    # ---- research-summary.json --------------------------------------------
    stages = [
        {
            "index": stage["index"],
            "type": stage["type"],
            "heading": stage["heading"],
            "lines": stage["lines"],
        }
        for stage in notebook.get("stages", [])
    ]

    research_summary = {
        "title": "Malware Detection Using Deep Learning and Correlation-Based Feature Selection",
        "subtitle": (
            "A PyTorch replication of Alomari et al. (2023) that measures how far "
            "the input feature space can be reduced before binary malware "
            "classification degrades."
        ),
        "tags": [
            "Cybersecurity",
            "Deep Learning",
            "Feature Selection",
            "Malware Classification",
        ],
        "reference": {
            "title": (
                "Malware Detection Using Deep Learning and Correlation-Based "
                "Feature Selection"
            ),
            "authors": [
                "Esraa Saleh Alomari",
                "Riyadh Rahef Nuiaa",
                "Zaid Abdi Alkareem Alyasseri",
                "Husam Jasim Mohammed",
                "Nor Samsiah Sani",
                "Mohd Isrul Esa",
                "Bashaer Abbuod Musawi",
            ],
            "journal": "Symmetry",
            "year": 2023,
            "volume": "15",
            "issue": "1",
            "articleNumber": "123",
            "doi": "10.3390/sym15010123",
            "doiUrl": "https://doi.org/10.3390/sym15010123",
            "license": "Open Access (CC BY, as published by MDPI)",
        },
        "methodology": {
            "objective": (
                "Classify Windows malware execution records as benign or malware "
                "using a deep neural network, and measure the accuracy cost of "
                "progressively smaller correlation-based feature configurations."
            ),
            "targetVariable": TARGET,
            "classMapping": LABEL_TO_CODE,
            "identifierExcluded": IDENTIFIER,
            "preprocessing": [
                "Load the raw CSV with pandas.",
                "Verify that the target has no missing values and encode benign=0, malware=1.",
                "Drop the hash identifier column so it cannot be used as a predictor.",
                "Report constant predictor columns.",
                "Fit a StandardScaler on the training split only and transform the validation and test splits.",
            ],
            "featureSelection": (
                "Pearson correlation with the binary target is computed and ranked, "
                "and the paper's four cumulative drop groups are applied to produce "
                "the 33 / 27 / 24 / 21 / 14 feature configurations."
            ),
            "splitStrategy": dataset["split"]["strategy"],
            "splitSizes": {
                "train": dataset["split"]["train"],
                "validation": dataset["split"]["validation"],
                "test": dataset["split"]["test"],
            },
            "architecture": {
                "summary": (
                    "Six fully connected ReLU layers with 50 units each, followed by "
                    "a two-unit softmax output layer."
                ),
                "layers": [
                    {"index": 1, "type": "Dense", "units": "n_features", "activation": "—"},
                    {"index": 2, "type": "Dense", "units": 50, "activation": "ReLU"},
                    {"index": 3, "type": "Dense", "units": 50, "activation": "ReLU"},
                    {"index": 4, "type": "Dense", "units": 50, "activation": "ReLU"},
                    {"index": 5, "type": "Dense", "units": 50, "activation": "ReLU"},
                    {"index": 6, "type": "Dense", "units": 50, "activation": "ReLU"},
                    {"index": 7, "type": "Dense", "units": 50, "activation": "ReLU"},
                    {"index": 8, "type": "Dense", "units": 2, "activation": "Softmax"},
                ],
                "hiddenLayers": 6,
                "hiddenUnits": 50,
                "outputUnits": 2,
                "outputActivation": "Softmax",
                "implementation": (
                    "PyTorch nn.Sequential of Linear/ReLU blocks. The final Linear "
                    "layer emits logits and torch.softmax is applied at inference; "
                    "CrossEntropyLoss consumes the logits directly during training."
                ),
            },
            "training": {
                "loss": "CrossEntropyLoss (sparse categorical cross-entropy)",
                "optimizer": "Adam",
                "learningRate": 0.001,
                "batchSize": 100,
                "epochs": 20,
                "randomSeed": SEED,
                "framework": "PyTorch",
                "documentedInPaper": [
                    "80/20 train/test split",
                    "20% of the training set used for validation",
                    "batch size 100",
                    "Adam optimizer",
                    "20 epochs",
                    "sparse categorical cross-entropy",
                    "six 50-unit ReLU dense layers with a 2-unit softmax output",
                ],
                "implementationChoicesNotInPaper": [
                    "StandardScaler fitted on the training split only (the paper does not clearly document a scaling procedure).",
                    "random_state=42 (the paper does not clearly document a random seed).",
                    "Stratified splitting (the paper states an 80/20 split but not that it is stratified).",
                ],
            },
            "evaluationMetrics": [
                {
                    "name": "Accuracy",
                    "description": "Share of held-out rows the model classifies correctly.",
                },
                {
                    "name": "Precision",
                    "description": "Share of predicted-malware rows that are truly malware.",
                },
                {
                    "name": "Recall",
                    "description": "Share of truly malware rows that the model detects.",
                },
                {
                    "name": "F1-score",
                    "description": "Harmonic mean of precision and recall.",
                },
                {
                    "name": "ROC-AUC",
                    "description": (
                        "Ranking quality of the malware probability score across all "
                        "thresholds. This metric is an addition of this replication; "
                        "the paper reports accuracy, precision, recall and F1."
                    ),
                },
            ],
        },
        "notebook": {
            "fileName": notebook.get("fileName"),
            "available": notebook.get("available", False),
            "cellCount": notebook.get("cellCount"),
            "codeCellCount": notebook.get("codeCellCount"),
            "markdownCellCount": notebook.get("markdownCellCount"),
            "hasSavedOutputs": notebook.get("hasSavedOutputs", False),
            "savedOutputCount": notebook.get("savedOutputCount", 0),
            "stages": stages,
            "codeCells": [
                {"index": c["index"], "source": c["source"]}
                for c in notebook.get("codeCells", [])
            ],
        },
        "projectFacts": {
            "datasetRows": dataset["rows"],
            "datasetColumns": dataset["columns"],
            "predictorFeatures": dataset["predictorCount"],
            "experiments": len(scenarios),
            "modelType": "Feed-forward deep neural network (PyTorch)",
            "uniqueIdentifiers": dataset["identifierStructure"]["uniqueIdentifiers"],
        },
    }
    write_json(os.path.join(args.out, "research-summary.json"), research_summary)

    print("\nSummary")
    print(f"  dataset          : {dataset['rows']} rows x {dataset['columns']} columns")
    print(f"  predictors       : {dataset['predictorCount']}")
    print(f"  constant columns : {len(dataset['constantColumns'])}")
    print(f"  scenarios        : {[s['label'] for s in scenarios]}")
    print(f"  measured results : {results.get('available')}")
    print(f"  notebook outputs : {notebook.get('savedOutputCount')} saved")
    return 0


if __name__ == "__main__":
    sys.exit(main())
