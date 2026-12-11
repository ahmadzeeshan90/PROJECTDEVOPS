import torch
import numpy as np
from typing import List, Dict, Any

from app.services.model_loader import get_model_loader
from app.services.preprocessing import PreprocessingService
from app.utils.errors import ValidationError, ModelNotFoundError


class PredictionService:
    def __init__(self):
        self.model_loader = get_model_loader()
        self.preprocessing = PreprocessingService()

    def predict_single(self, features: dict, configuration: str) -> Dict[str, Any]:
        if configuration not in self.model_loader.get_loaded_configurations():
            raise ModelNotFoundError(configuration)

        expected_features = self.model_loader.get_features(configuration)
        missing, extra = self.preprocessing.validate_features(features, expected_features)
        
        if missing:
            raise ValidationError(
                f"Missing required features: {missing}",
                details={"missing_features": missing, "expected_features": expected_features}
            )

        model = self.model_loader.get_model(configuration)
        scaler_mean, scaler_scale = self.model_loader.get_scaler(configuration)

        X = self.preprocessing.prepare_input(features, expected_features)
        X_scaled = self.preprocessing.apply_scaling(X, scaler_mean, scaler_scale)

        with torch.no_grad():
            logits = model(torch.tensor(X_scaled, dtype=torch.float32))
            probabilities = torch.softmax(logits, dim=1).numpy()[0]
            prediction = int(logits.argmax(dim=1).item())

        benign_prob = float(probabilities[0])
        malware_prob = float(probabilities[1])
        confidence = float(max(probabilities))
        class_label = "malware" if prediction == 1 else "benign"

        metadata = self.model_loader.get_metadata(configuration)
        model_version = f"{configuration}-features-v1"

        return {
            "prediction": class_label,
            "class_id": prediction,
            "confidence": confidence,
            "benign_probability": benign_prob,
            "malware_probability": malware_prob,
            "configuration": f"{configuration} features",
            "model_version": model_version
        }

    def predict_batch(self, records: List[dict], configuration: str) -> Dict[str, Any]:
        if configuration not in self.model_loader.get_loaded_configurations():
            raise ModelNotFoundError(configuration)

        expected_features = self.model_loader.get_features(configuration)
        
        for i, record in enumerate(records):
            missing, extra = self.preprocessing.validate_features(record, expected_features)
            if missing:
                raise ValidationError(
                    f"Record {i}: Missing required features: {missing}",
                    details={"record_index": i, "missing_features": missing}
                )

        model = self.model_loader.get_model(configuration)
        scaler_mean, scaler_scale = self.model_loader.get_scaler(configuration)

        X = self.preprocessing.prepare_batch(records, expected_features)
        X_scaled = self.preprocessing.apply_scaling(X, scaler_mean, scaler_scale)

        with torch.no_grad():
            logits = model(torch.tensor(X_scaled, dtype=torch.float32))
            probabilities = torch.softmax(logits, dim=1).numpy()
            predictions = logits.argmax(dim=1).numpy()

        results = []
        benign_count = 0
        malware_count = 0
        total_confidence = 0.0

        for i, (pred, probs) in enumerate(zip(predictions, probabilities)):
            benign_prob = float(probs[0])
            malware_prob = float(probs[1])
            confidence = float(max(probs))
            class_label = "malware" if pred == 1 else "benign"
            
            if pred == 1:
                malware_count += 1
            else:
                benign_count += 1
            total_confidence += confidence

            results.append({
                "prediction": class_label,
                "class_id": int(pred),
                "confidence": confidence,
                "benign_probability": benign_prob,
                "malware_probability": malware_prob,
                "configuration": f"{configuration} features",
                "model_version": f"{configuration}-features-v1"
            })

        summary = {
            "total_records": len(records),
            "benign_predictions": benign_count,
            "malware_predictions": malware_count,
            "average_confidence": total_confidence / len(records) if records else 0.0,
            "configuration": f"{configuration} features"
        }

        return {
            "predictions": results,
            "summary": summary
        }

    def get_model_info(self) -> Dict[str, Any]:
        registry = self.model_loader.get_registry()
        configurations = self.model_loader.get_loaded_configurations()
        
        input_features = {}
        for config in configurations:
            input_features[f"{config} features"] = self.model_loader.get_features(config)

        return {
            "architecture": {
                "type": "PaperDNN",
                "description": "6 Dense(50, ReLU) layers + Dense(2) output",
                "hidden_layers": 6,
                "hidden_units": 50,
                "output_units": 2,
                "activation": "ReLU",
                "output_activation": "Softmax (applied at inference)"
            },
            "framework": "PyTorch",
            "supported_configurations": [f"{c} features" for c in configurations],
            "input_features": input_features,
            "model_metadata": {
                config: self.model_loader.get_metadata(config) for config in configurations
            }
        }

    def get_features_info(self) -> Dict[str, Any]:
        configurations = self.model_loader.get_loaded_configurations()
        configs = {}
        for config in configurations:
            configs[f"{config} features"] = self.model_loader.get_features(config)
        
        return {
            "configurations": configs,
            "feature_descriptions": self._get_feature_descriptions()
        }

    def _get_feature_descriptions(self) -> Dict[str, str]:
        return {
            "prio": "Dynamic priority of a task",
            "static_prio": "Static priority of a task",
            "normal_prio": "Normal priority (without RT-inheritance)",
            "policy": "Task planning policy",
            "vm_pgoff": "Offset of the area in the file (in pages)",
            "vm_truncate_count": "Used to mark a vma as now dealt with",
            "task_size": "Current task size",
            "cached_hole_size": "Free address space hole size",
            "free_area_cache": "First address of space hole",
            "mm_users": "Space users",
            "map_count": "Count of memory areas",
            "hiwater_rss": "Peak of resident set size",
            "total_vm": "Total number of pages",
            "shared_vm": "Shared pages count",
            "exec_vm": "Executable pages count",
            "reserved_vm": "Reserved pages count",
            "nr_ptes": "Page table entries count",
            "end_data": "End address of code component",
            "last_interval": "Last interval time before thrashing",
            "nvcsw": "Volunteer context switches count",
            "nivcsw": "Involuntary context switches count",
            "min_flt": "Minor faults (page faults)",
            "maj_flt": "Major faults (page faults)",
            "fs_excl_counter": "Count of file system exclusive resources",
            "lock": "Read-write synchronization lock for file system access",
            "utime": "User time",
            "stime": "System time",
            "gtime": "Guest time",
            "cgtime": "Cumulative group time",
            "signal_nvcsw": "Cumulative resource counter",
            "usage_counter": "Task structure usage counter",
            "millisecond": "Time in milliseconds",
            "state": "State of the tasks (non-runnable, runnable, or stopped)"
        }

    def get_analytics(self) -> Dict[str, Any]:
        registry = self.model_loader.get_registry()
        scenarios = registry.get("scenarios", [])
        
        formatted_scenarios = []
        for scenario in scenarios:
            formatted_scenarios.append({
                "scenario": scenario.get("scenario"),
                "n_features": scenario.get("n_features"),
                "test_metrics": scenario.get("test_metrics"),
                "confusion_matrix": scenario.get("confusion_matrix"),
                "feature_names": scenario.get("feature_names")
            })

        return {
            "scenarios": formatted_scenarios,
            "provenance": {
                "source": "Locally trained models using Malware_Detection_Paper_Replication.ipynb methodology",
                "dataset": registry.get("dataset_path"),
                "seed": registry.get("seed"),
                "split_strategy": registry.get("split", {}).get("strategy"),
                "note": "Results are from local training, not from the published paper"
            }
        }
