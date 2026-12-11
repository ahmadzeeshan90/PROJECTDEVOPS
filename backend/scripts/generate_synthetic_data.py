#!/usr/bin/env python3
"""
Generate synthetic malware dataset for testing when the real Kaggle dataset is unavailable.

This creates a dataset with the same structure as the Malware dataset.csv:
- 35 columns (hash, classification, and 33 numerical features)
- 100,000 rows (50,000 benign, 50,000 malware)
- Features matching the paper's feature names

WARNING: This is synthetic data for testing only. It will NOT produce meaningful
model performance. Real training requires the actual Kaggle dataset.
"""

import numpy as np
import pandas as pd
from pathlib import Path

# Feature names from the paper (33 predictors + hash + classification)
FEATURE_NAMES = [
    "prio", "static_prio", "normal_prio", "policy", "vm_pgoff", "vm_truncate_count",
    "task_size", "cached_hole_size", "free_area_cache", "mm_users", "map_count",
    "hiwater_rss", "total_vm", "shared_vm", "exec_vm", "reserved_vm", "nr_ptes",
    "end_data", "last_interval", "nvcsw", "nivcsw", "min_flt", "maj_flt",
    "fs_excl_counter", "lock", "utime", "stime", "gtime", "cgtime", "signal_nvcsw",
    "usage_counter", "millisecond", "state"
]

# Hash values (100 unique hashes, each repeated 1000 times)
N_HASHES = 100
ROWS_PER_HASH = 1000
TOTAL_ROWS = N_HASHES * ROWS_PER_HASH  # 100,000

def generate_synthetic_data(output_path: str, seed: int = 42):
    """Generate synthetic dataset matching the expected structure."""
    np.random.seed(seed)
    
    # Generate hash identifiers
    hashes = [f"hash_{i:08x}" for i in range(N_HASHES)]
    hash_column = np.repeat(hashes, ROWS_PER_HASH)
    
    # Generate balanced classes (50% benign, 50% malware)
    n_benign = TOTAL_ROWS // 2
    n_malware = TOTAL_ROWS - n_benign
    classification = np.array(["benign"] * n_benign + ["malware"] * n_malware)
    np.random.shuffle(classification)
    
    # Generate features with different distributions for benign vs malware
    # This creates some separability but is still synthetic
    data = {"hash": hash_column, "classification": classification}
    
    for feature in FEATURE_NAMES:
        # Base distribution
        benign_vals = np.random.normal(0, 1, n_benign)
        malware_vals = np.random.normal(0.5, 1.2, n_malware)  # Slightly shifted
        
        # Combine and shuffle to match classification order
        combined = np.concatenate([benign_vals, malware_vals])
        # Reorder to match shuffled classification
        idx = np.argsort(classification != "benign")  # This won't work directly
        # Instead, let's generate in the same order as classification
        vals = np.where(classification == "benign", 
                       np.random.normal(0, 1, TOTAL_ROWS),
                       np.random.normal(0.5, 1.2, TOTAL_ROWS))
        data[feature] = vals
    
    df = pd.DataFrame(data)
    
    # Ensure column order: hash, features..., classification
    cols = ["hash"] + FEATURE_NAMES + ["classification"]
    df = df[cols]
    
    # Save
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)
    
    print(f"Generated synthetic dataset: {output_path}")
    print(f"Shape: {df.shape}")
    print(f"Class distribution:\n{df['classification'].value_counts()}")
    print(f"Unique hashes: {df['hash'].nunique()}")
    print(f"\nColumn names: {list(df.columns)}")
    
    return df


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Generate synthetic malware dataset")
    parser.add_argument("--output", default="Malware dataset.csv", help="Output CSV path")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    args = parser.parse_args()
    
    generate_synthetic_data(args.output, args.seed)
