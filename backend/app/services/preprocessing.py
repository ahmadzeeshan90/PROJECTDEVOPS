import numpy as np
from typing import List, Tuple


class PreprocessingService:
    @staticmethod
    def validate_features(features: dict, expected_features: List[str]) -> Tuple[List[str], List[str]]:
        missing = [f for f in expected_features if f not in features]
        extra = [f for f in features if f not in expected_features]
        return missing, extra

    @staticmethod
    def prepare_input(features: dict, feature_order: List[str]) -> np.ndarray:
        values = [features[name] for name in feature_order]
        return np.array(values, dtype=np.float32).reshape(1, -1)

    @staticmethod
    def prepare_batch(records: List[dict], feature_order: List[str]) -> np.ndarray:
        batch = []
        for record in records:
            values = [record[name] for name in feature_order]
            batch.append(values)
        return np.array(batch, dtype=np.float32)

    @staticmethod
    def scale_features(X: np.ndarray, scaler_mean: np.ndarray, scaler_scale: np.ndarray) -> np.ndarray:
        return (X - scaler_mean) / scaler_scale

    @staticmethod
    def apply_scaling(X: np.ndarray, scaler_mean: np.ndarray, scaler_scale: np.ndarray) -> np.ndarray:
        return (X - scaler_mean) / scaler_scale
