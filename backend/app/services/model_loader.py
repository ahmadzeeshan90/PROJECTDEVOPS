import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import torch

from app.config import config
from app.utils.errors import ModelLoadError, ModelNotFoundError


logger = logging.getLogger(__name__)


class ModelLoader:
    def __init__(self, models_dir: Path):
        self.models_dir = Path(models_dir)
        self._models: Dict[str, torch.nn.Module] = {}
        self._scalers: Dict[str, Tuple[np.ndarray, np.ndarray]] = {}
        self._metadata: Dict[str, dict] = {}
        self._feature_sets: Dict[str, List[str]] = {}
        self._loaded_configs: List[str] = []

    def load_all(self, configurations: List[str]) -> Dict[str, bool]:
        results = {}
        for config_name in configurations:
            try:
                self.load_configuration(config_name)
                results[config_name] = True
                logger.info(f"Loaded model for configuration: {config_name} features")
            except Exception as e:
                logger.error(f"Failed to load model for {config_name}: {e}")
                results[config_name] = False
        self._loaded_configs = [c for c, success in results.items() if success]
        return results

    def load_configuration(self, configuration: str) -> None:
        if configuration in self._models:
            return

        config_dir = self.models_dir / f"model_{configuration}_features"
        if not config_dir.exists():
            raise ModelNotFoundError(configuration)

        model_path = config_dir / f"model_{configuration}_features.pt"
        mean_path = config_dir / f"scaler_mean_{configuration}.npy"
        scale_path = config_dir / f"scaler_scale_{configuration}.npy"
        metadata_path = config_dir / f"metadata_{configuration}.json"

        if not all(p.exists() for p in [model_path, mean_path, scale_path, metadata_path]):
            raise ModelLoadError(f"Missing model artifacts for configuration {configuration}")

        with open(metadata_path, "r") as f:
            metadata = json.load(f)

        n_features = metadata["n_features"]
        model = self._create_model(n_features)
        
        state_dict = torch.load(model_path, map_location="cpu", weights_only=True)
        model.load_state_dict(state_dict["model_state_dict"])
        model.eval()

        scaler_mean = np.load(mean_path)
        scaler_scale = np.load(scale_path)

        self._models[configuration] = model
        self._scalers[configuration] = (scaler_mean, scaler_scale)
        self._metadata[configuration] = metadata
        self._feature_sets[configuration] = metadata["feature_names"]

    def _create_model(self, n_features: int) -> torch.nn.Module:
        class PaperDNN(torch.nn.Module):
            def __init__(self, n_features: int):
                super().__init__()
                layers = [
                    torch.nn.Linear(n_features, 50),
                    torch.nn.ReLU(),
                ]
                for _ in range(5):
                    layers.extend([
                        torch.nn.Linear(50, 50),
                        torch.nn.ReLU()
                    ])
                layers.append(torch.nn.Linear(50, 2))
                self.network = torch.nn.Sequential(*layers)

            def forward(self, x):
                return self.network(x)

        return PaperDNN(n_features)

    def get_model(self, configuration: str) -> torch.nn.Module:
        if configuration not in self._models:
            self.load_configuration(configuration)
        return self._models[configuration]

    def get_scaler(self, configuration: str) -> Tuple[np.ndarray, np.ndarray]:
        if configuration not in self._scalers:
            self.load_configuration(configuration)
        return self._scalers[configuration]

    def get_metadata(self, configuration: str) -> dict:
        if configuration not in self._metadata:
            self.load_configuration(configuration)
        return self._metadata[configuration]

    def get_features(self, configuration: str) -> List[str]:
        if configuration not in self._feature_sets:
            self.load_configuration(configuration)
        return self._feature_sets[configuration]

    def is_loaded(self, configuration: str) -> bool:
        return configuration in self._models

    def get_loaded_configurations(self) -> List[str]:
        return self._loaded_configs.copy()

    def get_all_metadata(self) -> Dict[str, dict]:
        return {k: v for k, v in self._metadata.items()}

    def get_registry(self) -> dict:
        registry_path = self.models_dir / "model_registry.json"
        if registry_path.exists():
            with open(registry_path, "r") as f:
                return json.load(f)
        return {}


_model_loader: Optional[ModelLoader] = None


def get_model_loader() -> ModelLoader:
    global _model_loader
    if _model_loader is None:
        from flask import current_app
        models_dir = current_app.config["MODELS_DIR"]
        _model_loader = ModelLoader(models_dir)
    return _model_loader


def init_model_loader(app) -> ModelLoader:
    global _model_loader
    models_dir = app.config["MODELS_DIR"]
    _model_loader = ModelLoader(models_dir)
    configurations = app.config["SUPPORTED_CONFIGURATIONS"]
    results = _model_loader.load_all(configurations)
    loaded_count = sum(1 for v in results.values() if v)
    app.logger.info(f"Loaded {loaded_count}/{len(configurations)} model configurations")
    return _model_loader
