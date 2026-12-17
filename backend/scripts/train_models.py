#!/usr/bin/env python3
"""
Train the five PaperDNN configurations (33 / 27 / 24 / 21 / 14 predictors) and
write the artefacts the Flask API loads.

Protocol (identical to the research notebook):
  * drop `hash`, encode `classification` (benign = 0, malware = 1)
  * 80/20 stratified train/test split, then 20% of train for validation
  * StandardScaler fitted on the training split only
  * 6 x Dense(50, ReLU) + Dense(2), Adam, lr 0.001, batch 100, 20 epochs, seed 42

Usage:
    python scripts/train_models.py --dataset "../Malware dataset.csv" --output models
"""

import argparse
import json
import random
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import (
    accuracy_score, confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

DROP_1 = ["vm_truncate_count", "shared_vm", "exec_vm", "nvcsw", "maj_flt", "utime"]
DROP_2 = DROP_1 + ["static_prio", "map_count", "end_data"]
DROP_3 = DROP_2 + ["nivcsw", "fs_excl_counter", "reserved_vm"]
DROP_4 = DROP_3 + ["mm_users", "state", "total_vm", "free_area_cache", "stime", "gtime", "millisecond"]
DROPS = {"33": [], "27": DROP_1, "24": DROP_2, "21": DROP_3, "14": DROP_4}


class PaperDNN(nn.Module):
    """First Dense layer plus five hidden Dense layers (50 ReLU units) and a 2-unit output."""

    def __init__(self, n_features: int):
        super().__init__()
        layers = [nn.Linear(n_features, 50), nn.ReLU()]
        for _ in range(5):
            layers.extend([nn.Linear(50, 50), nn.ReLU()])
        layers.append(nn.Linear(50, 2))
        self.network = nn.Sequential(*layers)

    def forward(self, x):
        return self.network(x)


def seed_everything(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def train_one(name, features, df, y, idx, args):
    train_idx, val_idx, test_idx = idx
    seed_everything(args.seed)

    scaler = StandardScaler()
    x_train = scaler.fit_transform(df.iloc[train_idx][features]).astype(np.float32)
    x_val = scaler.transform(df.iloc[val_idx][features]).astype(np.float32)
    x_test = scaler.transform(df.iloc[test_idx][features]).astype(np.float32)
    y_train, y_val, y_test = y[train_idx], y[val_idx], y[test_idx]

    model = PaperDNN(len(features))
    optimizer = torch.optim.Adam(model.parameters(), lr=args.lr)
    criterion = nn.CrossEntropyLoss()
    loader = DataLoader(
        TensorDataset(torch.tensor(x_train), torch.tensor(y_train, dtype=torch.long)),
        batch_size=args.batch_size, shuffle=True,
    )
    xv, yv = torch.tensor(x_val), torch.tensor(y_val, dtype=torch.long)

    for epoch in range(args.epochs):
        model.train()
        total_loss, correct, total = 0.0, 0, 0
        for xb, yb in loader:
            optimizer.zero_grad()
            logits = model(xb)
            loss = criterion(logits, yb)
            loss.backward()
            optimizer.step()
            total_loss += loss.item() * len(yb)
            correct += (logits.argmax(1) == yb).sum().item()
            total += len(yb)
        model.eval()
        with torch.no_grad():
            val_logits = model(xv)
            val_loss = criterion(val_logits, yv).item()
            val_acc = (val_logits.argmax(1) == yv).float().mean().item()
        print(f"[{name}] epoch {epoch + 1:02d}/{args.epochs} loss={total_loss / total:.4f} "
              f"acc={correct / total:.4f} val_loss={val_loss:.4f} val_acc={val_acc:.4f}", flush=True)

    model.eval()
    with torch.no_grad():
        logits = model(torch.tensor(x_test))
        prob = torch.softmax(logits, dim=1)[:, 1].numpy()
        pred = logits.argmax(1).numpy()
    tn, fp, fn, tp = confusion_matrix(y_test, pred).ravel()
    metrics = {
        "Accuracy": float(accuracy_score(y_test, pred)),
        "Precision": float(precision_score(y_test, pred, zero_division=0)),
        "Recall": float(recall_score(y_test, pred, zero_division=0)),
        "F1": float(f1_score(y_test, pred, zero_division=0)),
        "ROC_AUC": float(roc_auc_score(y_test, prob)),
    }
    return model, scaler, metrics, {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True)
    ap.add_argument("--output", default="models")
    ap.add_argument("--epochs", type=int, default=20)
    ap.add_argument("--batch-size", type=int, default=100)
    ap.add_argument("--lr", type=float, default=0.001)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--configs", nargs="*", default=list(DROPS))
    args = ap.parse_args()
    torch.set_num_threads(2)

    df = pd.read_csv(args.dataset)
    label = df["classification"].astype(str).str.strip().str.lower()
    y = label.map({"benign": 0, "malware": 1, "0": 0, "1": 1}).to_numpy()
    if np.isnan(y.astype(float)).any():
        raise SystemExit("Unexpected values in the classification column")
    y = y.astype(int)
    x_cols = [c for c in df.columns if c not in ("hash", "classification")]
    df = df[x_cols].apply(pd.to_numeric)

    idx = np.arange(len(df))
    train_idx, test_idx = train_test_split(idx, test_size=0.20, stratify=y, random_state=args.seed)
    train_idx, val_idx = train_test_split(train_idx, test_size=0.20, stratify=y[train_idx], random_state=args.seed)
    print(f"train={len(train_idx)} val={len(val_idx)} test={len(test_idx)}", flush=True)

    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    registry_scenarios, rows = [], []
    training_config = {
        "optimizer": "Adam", "learning_rate": args.lr, "batch_size": args.batch_size,
        "epochs": args.epochs, "loss": "CrossEntropyLoss", "random_seed": args.seed, "framework": "PyTorch",
    }

    for cfg in args.configs:
        features = [c for c in x_cols if c not in DROPS[cfg]]
        model, scaler, metrics, cm = train_one(f"{cfg} features", features, df, y,
                                               (train_idx, val_idx, test_idx), args)
        d = out / f"model_{cfg}_features"
        d.mkdir(parents=True, exist_ok=True)
        torch.save({"model_state_dict": model.state_dict()}, d / f"model_{cfg}_features.pt")
        np.save(d / f"scaler_mean_{cfg}.npy", scaler.mean_)
        np.save(d / f"scaler_scale_{cfg}.npy", scaler.scale_)
        meta = {
            "scenario": f"{cfg} features", "n_features": len(features),
            "feature_names": features, "feature_order": features,
            "scaler_mean": scaler.mean_.tolist(), "scaler_scale": scaler.scale_.tolist(),
            "model_architecture": {
                "type": "PaperDNN", "input_features": len(features), "hidden_layers": 6,
                "hidden_units": 50, "output_units": 2, "activation": "ReLU",
                "output_activation": "Softmax (applied at inference)",
            },
            "training_config": training_config, "test_metrics": metrics, "confusion_matrix": cm,
        }
        (d / f"metadata_{cfg}.json").write_text(json.dumps(meta, indent=2))
        registry_scenarios.append(meta)
        rows.append({"Scenario": f"{cfg} features", "Features": len(features), **metrics,
                     "TN": cm["tn"], "FP": cm["fp"], "FN": cm["fn"], "TP": cm["tp"]})
        print(f"[{cfg} features] test accuracy={metrics['Accuracy']:.5f}", flush=True)

    registry = {
        "seed": args.seed, "dataset_path": Path(args.dataset).name,
        "dataset_shape": [int(len(df)), int(len(df.columns)) + 2],
        "target_mapping": {"benign": 0, "malware": 1}, "identifier_column": "hash",
        "feature_configurations": {k: len([c for c in x_cols if c not in DROPS[k]]) for k in DROPS},
        "split": {"train": int(len(train_idx)), "validation": int(len(val_idx)), "test": int(len(test_idx)),
                  "strategy": "80/20 stratified train-test, 20% of train for validation"},
        "training_config": {k: training_config[k] for k in
                            ("epochs", "batch_size", "learning_rate", "optimizer", "loss", "framework")},
        "model_architecture": {"type": "PaperDNN", "hidden_layers": 6, "hidden_units": 50,
                               "output_units": 2, "activation": "ReLU"},
        "scenarios": registry_scenarios,
    }
    if len(args.configs) == len(DROPS):
        (out / "model_registry.json").write_text(json.dumps(registry, indent=2))
        pd.DataFrame(rows).to_csv(out / "training_results.csv", index=False)
    print("Done.", flush=True)


if __name__ == "__main__":
    main()
