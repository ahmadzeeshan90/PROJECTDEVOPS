#!/usr/bin/env python3
"""
Training script for Malware Detection models.

Reproduces the exact methodology from Malware_Detection_Paper_Replication.ipynb:
- Loads the malware dataset
- Applies the paper's 5 feature configurations (33, 27, 24, 21, 14 features)
- Trains a 6-layer Dense DNN (50 units each, ReLU) with 2-unit output
- Uses Adam optimizer, lr=0.001, batch_size=100, 20 epochs
- StandardScaler fitted on training data only
- Stratified 80/20 train/test split, 20% of train for validation
- Saves model weights, scaler parameters, and metadata for each configuration
"""

import os
import json
import random
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from torch.utils.data import TensorDataset, DataLoader
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix
)

SEED = 42
random.seed(SEED)
np.random.seed(SEED)
torch.manual_seed(SEED)

TARGET = "classification"
IDENTIFIER = "hash"
LABEL_TO_CODE = {"benign": 0, "malware": 1}

DROP_GROUPS = [
    {
        "group": "G1",
        "removes": [
            "vm_truncate_count", "shared_vm", "exec_vm", "nvcsw", "maj_flt", "utime"
        ],
    },
    {
        "group": "G2",
        "removes": ["static_prio", "map_count", "end_data"],
    },
    {
        "group": "G3",
        "removes": ["nivcsw", "fs_excl_counter", "reserved_vm"],
    },
    {
        "group": "G4",
        "removes": [
            "mm_users", "state", "total_vm", "free_area_cache", "stime", "gtime", "millisecond"
        ],
    },
]

SCENARIO_ORDER = ["33", "27", "24", "21", "14"]


class PaperDNN(nn.Module):
    """Paper's DNN architecture: 6 Dense(50, ReLU) layers + Dense(2) output."""

    def __init__(self, n_features: int):
        super().__init__()
        layers = [
            nn.Linear(n_features, 50),
            nn.ReLU(),
        ]
        for _ in range(5):
            layers.extend([
                nn.Linear(50, 50),
                nn.ReLU()
            ])
        layers.append(nn.Linear(50, 2))
        self.network = nn.Sequential(*layers)

    def forward(self, x):
        return self.network(x)


def build_model(n_features: int) -> PaperDNN:
    return PaperDNN(n_features)


def prepare_arrays(df: pd.DataFrame, y: np.ndarray, features: list[str],
                   train_idx: np.ndarray, val_idx: np.ndarray, test_idx: np.ndarray):
    """Prepare scaled arrays for a given feature set."""
    scaler = StandardScaler()
    X_train = scaler.fit_transform(df.iloc[train_idx][features]).astype(np.float32)
    X_val = scaler.transform(df.iloc[val_idx][features]).astype(np.float32)
    X_test = scaler.transform(df.iloc[test_idx][features]).astype(np.float32)

    y_train = y[train_idx]
    y_val = y[val_idx]
    y_test = y[test_idx]

    return X_train, X_val, X_test, y_train, y_val, y_test, scaler


def train_model(features: list[str], df: pd.DataFrame, y: np.ndarray,
                train_idx: np.ndarray, val_idx: np.ndarray, test_idx: np.ndarray,
                epochs: int = 20, batch_size: int = 100, lr: float = 0.001):
    """Train model for a given feature configuration."""
    X_train, X_val, X_test, y_train, y_val, y_test, scaler = prepare_arrays(
        df, y, features, train_idx, val_idx, test_idx
    )

    model = build_model(len(features))
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    criterion = nn.CrossEntropyLoss()

    train_ds = TensorDataset(
        torch.tensor(X_train),
        torch.tensor(y_train, dtype=torch.long)
    )
    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True)

    history = {
        "loss": [],
        "accuracy": [],
        "val_loss": [],
        "val_accuracy": []
    }

    for epoch in range(epochs):
        model.train()
        running_loss = 0.0
        correct = 0
        total = 0

        for xb, yb in train_loader:
            optimizer.zero_grad()
            logits = model(xb)
            loss = criterion(logits, yb)
            loss.backward()
            optimizer.step()

            running_loss += loss.item() * len(yb)
            correct += (logits.argmax(dim=1) == yb).sum().item()
            total += len(yb)

        model.eval()
        with torch.no_grad():
            val_logits = model(torch.tensor(X_val))
            val_loss = criterion(
                val_logits,
                torch.tensor(y_val, dtype=torch.long)
            ).item()
            val_pred = val_logits.argmax(dim=1).numpy()

        history["loss"].append(running_loss / total)
        history["accuracy"].append(correct / total)
        history["val_loss"].append(val_loss)
        history["val_accuracy"].append(accuracy_score(y_val, val_pred))

        print(
            f"Epoch {epoch+1:02d}/{epochs} | "
            f"loss={history['loss'][-1]:.4f} | "
            f"acc={history['accuracy'][-1]:.4f} | "
            f"val_loss={val_loss:.4f} | "
            f"val_acc={history['val_accuracy'][-1]:.4f}"
        )

    return model, scaler, history, (X_test, y_test)


def evaluate_model(model: PaperDNN, scaler: StandardScaler, features: list[str],
                   test_data: tuple, df: pd.DataFrame, y: np.ndarray,
                   train_idx: np.ndarray, val_idx: np.ndarray, test_idx: np.ndarray):
    """Evaluate model on test set."""
    X_test, y_test = test_data

    model.eval()
    with torch.no_grad():
        logits = model(torch.tensor(X_test))
        probabilities = torch.softmax(logits, dim=1)[:, 1].numpy()
        predictions = logits.argmax(dim=1).numpy()

    metrics = {
        "Accuracy": float(accuracy_score(y_test, predictions)),
        "Precision": float(precision_score(y_test, predictions, zero_division=0)),
        "Recall": float(recall_score(y_test, predictions, zero_division=0)),
        "F1": float(f1_score(y_test, predictions, zero_division=0)),
        "ROC_AUC": float(roc_auc_score(y_test, probabilities))
    }

    cm = confusion_matrix(y_test, predictions)
    tn, fp, fn, tp = cm.ravel()

    print(pd.DataFrame(metrics.items(), columns=["Metric", "Score"]))
    print(f"Confusion Matrix: TN={tn}, FP={fp}, FN={fn}, TP={tp}")

    return predictions, probabilities, metrics, (int(tn), int(fp), int(fn), int(tp))


def get_feature_sets(all_features: list[str]) -> dict[str, list[str]]:
    """Build the 5 feature configurations matching the paper."""
    cumulative = []
    feature_sets = {"33": all_features}

    for i, size in enumerate(SCENARIO_ORDER[1:], 1):
        group = DROP_GROUPS[i - 1]
        cumulative.extend(group["removes"])
        feature_sets[size] = [c for c in all_features if c not in cumulative]

    return feature_sets


def save_model_artifacts(model: PaperDNN, scaler: StandardScaler, features: list[str],
                         scenario: str, metrics: dict, cm_counts: tuple,
                         history: dict, output_dir: Path):
    """Save model weights, scaler parameters, and metadata."""
    scenario_dir = output_dir / f"model_{scenario}_features"
    scenario_dir.mkdir(parents=True, exist_ok=True)

    model_path = scenario_dir / f"model_{scenario}_features.pt"
    torch.save({
        "model_state_dict": model.state_dict(),
        "features": features,
        "n_features": len(features),
        "seed": SEED,
        "architecture": "6 Dense(50, ReLU) layers + Dense(2) output",
        "optimizer": "Adam",
        "learning_rate": 0.001,
        "batch_size": 100,
        "epochs": 20,
        "metrics": metrics,
        "confusion_matrix": {
            "tn": cm_counts[0], "fp": cm_counts[1],
            "fn": cm_counts[2], "tp": cm_counts[3]
        },
        "training_history": history
    }, model_path)

    np.save(scenario_dir / f"scaler_mean_{scenario}.npy", scaler.mean_)
    np.save(scenario_dir / f"scaler_scale_{scenario}.npy", scaler.scale_)

    metadata = {
        "scenario": f"{scenario} features",
        "n_features": len(features),
        "feature_names": features,
        "feature_order": features,
        "scaler_mean": scaler.mean_.tolist(),
        "scaler_scale": scaler.scale_.tolist(),
        "model_architecture": {
            "type": "PaperDNN",
            "input_features": len(features),
            "hidden_layers": 6,
            "hidden_units": 50,
            "output_units": 2,
            "activation": "ReLU",
            "output_activation": "Softmax (applied at inference)"
        },
        "training_config": {
            "optimizer": "Adam",
            "learning_rate": 0.001,
            "batch_size": 100,
            "epochs": 20,
            "loss": "CrossEntropyLoss",
            "random_seed": SEED,
            "framework": "PyTorch"
        },
        "test_metrics": metrics,
        "confusion_matrix": {
            "tn": cm_counts[0], "fp": cm_counts[1],
            "fn": cm_counts[2], "tp": cm_counts[3]
        }
    }

    with open(scenario_dir / f"metadata_{scenario}.json", "w") as f:
        json.dump(metadata, f, indent=2)

    print(f"Saved artifacts for {scenario}-feature model to {scenario_dir}")
    return metadata


def main():
    parser = argparse.ArgumentParser(description="Train malware detection models")
    parser.add_argument("--dataset", required=True, help="Path to 'Malware dataset.csv'")
    parser.add_argument("--output", default="backend/models", help="Output directory for models")
    parser.add_argument("--epochs", type=int, default=20, help="Training epochs")
    parser.add_argument("--batch-size", type=int, default=100, help="Batch size")
    parser.add_argument("--lr", type=float, default=0.001, help="Learning rate")
    args = parser.parse_args()

    dataset_path = Path(args.dataset)
    if not dataset_path.exists():
        raise FileNotFoundError(f"Dataset not found: {dataset_path}")

    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"Loading dataset from {dataset_path}")
    df = pd.read_csv(dataset_path)
    print(f"Dataset shape: {df.shape}")

    df[TARGET] = df[TARGET].map(LABEL_TO_CODE)
    if df[TARGET].isna().any():
        raise ValueError("Unexpected target labels found.")

    X = df.drop(columns=[IDENTIFIER, TARGET]).copy()
    y = df[TARGET].astype(int).to_numpy()
    all_features = list(X.columns)
    print(f"Predictors: {len(all_features)} features")

    feature_sets = get_feature_sets(all_features)
    for k, v in feature_sets.items():
        print(f"  {k} features: {len(v)}")

    train_idx, test_idx = train_test_split(
        np.arange(len(df)), test_size=0.20, stratify=y, random_state=SEED
    )
    train_idx, val_idx = train_test_split(
        train_idx, test_size=0.20, stratify=y[train_idx], random_state=SEED
    )
    print(f"Train: {len(train_idx)}, Val: {len(val_idx)}, Test: {len(test_idx)}")

    all_results = []
    all_metadata = []

    for scenario in SCENARIO_ORDER:
        features = feature_sets[scenario]
        print(f"\n===== Scenario: {scenario} features ({len(features)}) =====")

        model, scaler, history, test_data = train_model(
            features, df, y, train_idx, val_idx, test_idx,
            epochs=args.epochs, batch_size=args.batch_size, lr=args.lr
        )

        predictions, probabilities, metrics, cm_counts = evaluate_model(
            model, scaler, features, test_data, df, y, train_idx, val_idx, test_idx
        )

        row = {
            "Scenario": f"{scenario} features",
            "Features": len(features),
            **metrics,
            "TN": cm_counts[0], "FP": cm_counts[1], "FN": cm_counts[2], "TP": cm_counts[3]
        }
        all_results.append(row)

        metadata = save_model_artifacts(
            model, scaler, features, scenario, metrics, cm_counts, history, output_dir
        )
        all_metadata.append(metadata)

    results_df = pd.DataFrame(all_results)
    results_path = output_dir / "training_results.csv"
    results_df.to_csv(results_path, index=False)
    print(f"\nSaved training results to {results_path}")
    print(results_df.to_string(index=False))

    summary_metadata = {
        "seed": SEED,
        "dataset_path": str(dataset_path),
        "dataset_shape": list(df.shape),
        "target_mapping": LABEL_TO_CODE,
        "identifier_column": IDENTIFIER,
        "feature_configurations": {k: len(v) for k, v in feature_sets.items()},
        "split": {
            "train": int(len(train_idx)),
            "validation": int(len(val_idx)),
            "test": int(len(test_idx)),
            "strategy": "80/20 stratified train-test, 20% of train for validation"
        },
        "training_config": {
            "epochs": args.epochs,
            "batch_size": args.batch_size,
            "learning_rate": args.lr,
            "optimizer": "Adam",
            "loss": "CrossEntropyLoss",
            "framework": "PyTorch"
        },
        "model_architecture": {
            "type": "PaperDNN",
            "hidden_layers": 6,
            "hidden_units": 50,
            "output_units": 2,
            "activation": "ReLU"
        },
        "scenarios": all_metadata
    }

    with open(output_dir / "model_registry.json", "w") as f:
        json.dump(summary_metadata, f, indent=2)

    print(f"\nSaved model registry to {output_dir / 'model_registry.json'}")
    print("\nTraining complete!")


if __name__ == "__main__":
    main()
