import sys
from pathlib import Path
import pytest
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import torch

from app import create_app
from app.services.model_loader import ModelLoader
from app.services.preprocessing import PreprocessingService
from app.schemas.prediction_schema import PredictionRequest, BatchPredictionRequest


@pytest.fixture
def app():
    app = create_app("testing")
    yield app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def mock_model_loader():
    with patch("app.services.prediction_service.get_model_loader") as mock:
        loader = MagicMock(spec=ModelLoader)
        loader.get_loaded_configurations.return_value = ["33", "27", "24", "21", "14"]
        loader.get_features.return_value = ["feature1", "feature2", "feature3"]
        loader.get_model.return_value = MagicMock()
        loader.get_scaler.return_value = (np.array([0.0, 0.0, 0.0]), np.array([1.0, 1.0, 1.0]))
        loader.get_metadata.return_value = {
            "n_features": 3,
            "test_metrics": {"Accuracy": 0.99},
            "confusion_matrix": {"tn": 100, "fp": 1, "fn": 1, "tp": 98}
        }
        loader.get_registry.return_value = {
            "seed": 42,
            "dataset_path": "test.csv",
            "split": {"strategy": "test split"},
            "scenarios": [
                {
                    "scenario": "33 features",
                    "n_features": 33,
                    "test_metrics": {"Accuracy": 0.99, "Precision": 0.99, "Recall": 0.99, "F1": 0.99, "ROC_AUC": 0.99},
                    "confusion_matrix": {"tn": 100, "fp": 1, "fn": 1, "tp": 98},
                    "feature_names": ["f1", "f2", "f3"]
                }
            ]
        }
        mock.return_value = loader
        yield loader


class TestHealthEndpoints:
    def test_health_endpoint(self, client, mock_model_loader):
        response = client.get("/api/health")
        assert response.status_code == 200
        data = response.get_json()
        assert "status" in data
        assert "version" in data
        assert "models_loaded" in data
        assert "model_configurations" in data

    def test_model_info_endpoint(self, client, mock_model_loader):
        response = client.get("/api/model/info")
        assert response.status_code == 200
        data = response.get_json()
        assert "architecture" in data
        assert "framework" in data
        assert "supported_configurations" in data

    def test_features_endpoint(self, client, mock_model_loader):
        response = client.get("/api/features")
        assert response.status_code == 200
        data = response.get_json()
        assert "configurations" in data
        assert "feature_descriptions" in data

    def test_analytics_endpoint(self, client, mock_model_loader):
        response = client.get("/api/analytics")
        assert response.status_code == 200
        data = response.get_json()
        assert "scenarios" in data
        assert "provenance" in data


class TestPredictionEndpoints:
    def test_valid_single_prediction(self, client, mock_model_loader):
        mock_model = mock_model_loader.get_model.return_value
        mock_model.return_value = torch.tensor([[2.0, 0.5]])
        
        payload = {
            "features": {"feature1": 1.0, "feature2": 2.0, "feature3": 3.0},
            "configuration": "33"
        }
        response = client.post("/api/predict", json=payload)
        assert response.status_code == 200
        data = response.get_json()
        assert "prediction" in data
        assert "class_id" in data
        assert "confidence" in data
        assert "benign_probability" in data
        assert "malware_probability" in data

    def test_invalid_configuration(self, client, mock_model_loader):
        mock_model_loader.get_loaded_configurations.return_value = ["33"]
        
        payload = {
            "features": {"feature1": 1.0, "feature2": 2.0, "feature3": 3.0},
            "configuration": "99"
        }
        response = client.post("/api/predict", json=payload)
        # Pydantic validation catches invalid config before service layer
        assert response.status_code == 422

    def test_missing_features(self, client, mock_model_loader):
        mock_model_loader.get_features.return_value = ["feature1", "feature2", "feature3"]
        
        payload = {
            "features": {"feature1": 1.0, "feature2": 2.0},
            "configuration": "33"
        }
        response = client.post("/api/predict", json=payload)
        assert response.status_code == 422
        data = response.get_json()
        assert "error" in data

    def test_non_numeric_features(self, client, mock_model_loader):
        payload = {
            "features": {"feature1": "not_a_number", "feature2": 2.0, "feature3": 3.0},
            "configuration": "33"
        }
        response = client.post("/api/predict", json=payload)
        assert response.status_code == 422

    def test_empty_features(self, client, mock_model_loader):
        payload = {
            "features": {},
            "configuration": "33"
        }
        response = client.post("/api/predict", json=payload)
        assert response.status_code == 422

    def test_valid_batch_prediction(self, client, mock_model_loader):
        mock_model = mock_model_loader.get_model.return_value
        mock_model.return_value = torch.tensor([[2.0, 0.5], [0.5, 2.0]])
        
        payload = {
            "records": [
                {"features": {"feature1": 1.0, "feature2": 2.0, "feature3": 3.0}, "configuration": "33"},
                {"features": {"feature1": 2.0, "feature2": 3.0, "feature3": 4.0}, "configuration": "33"}
            ]
        }
        response = client.post("/api/predict/batch", json=payload)
        assert response.status_code == 200
        data = response.get_json()
        assert "predictions" in data
        assert "summary" in data
        assert len(data["predictions"]) == 2

    def test_batch_mixed_configurations(self, client, mock_model_loader):
        payload = {
            "records": [
                {"features": {"feature1": 1.0, "feature2": 2.0, "feature3": 3.0}, "configuration": "33"},
                {"features": {"feature1": 2.0, "feature2": 3.0, "feature3": 4.0}, "configuration": "27"}
            ]
        }
        response = client.post("/api/predict/batch", json=payload)
        assert response.status_code == 422

    def test_batch_too_many_records(self, client, mock_model_loader):
        payload = {
            "records": [
                {"features": {"feature1": 1.0, "feature2": 2.0, "feature3": 3.0}, "configuration": "33"}
            ] * 1001
        }
        response = client.post("/api/predict/batch", json=payload)
        assert response.status_code == 422


class TestPreprocessingService:
    def test_validate_features_all_present(self):
        service = PreprocessingService()
        features = {"a": 1.0, "b": 2.0, "c": 3.0}
        expected = ["a", "b", "c"]
        missing, extra = service.validate_features(features, expected)
        assert missing == []
        assert extra == []

    def test_validate_features_missing(self):
        service = PreprocessingService()
        features = {"a": 1.0, "b": 2.0}
        expected = ["a", "b", "c"]
        missing, extra = service.validate_features(features, expected)
        assert missing == ["c"]
        assert extra == []

    def test_validate_features_extra(self):
        service = PreprocessingService()
        features = {"a": 1.0, "b": 2.0, "c": 3.0, "d": 4.0}
        expected = ["a", "b", "c"]
        missing, extra = service.validate_features(features, expected)
        assert missing == []
        assert extra == ["d"]

    def test_prepare_input(self):
        service = PreprocessingService()
        features = {"a": 1.0, "b": 2.0, "c": 3.0}
        order = ["a", "b", "c"]
        X = service.prepare_input(features, order)
        assert X.shape == (1, 3)
        assert np.array_equal(X[0], [1.0, 2.0, 3.0])

    def test_prepare_batch(self):
        service = PreprocessingService()
        records = [
            {"a": 1.0, "b": 2.0, "c": 3.0},
            {"a": 4.0, "b": 5.0, "c": 6.0}
        ]
        order = ["a", "b", "c"]
        X = service.prepare_batch(records, order)
        assert X.shape == (2, 3)
        assert np.array_equal(X[0], [1.0, 2.0, 3.0])
        assert np.array_equal(X[1], [4.0, 5.0, 6.0])

    def test_apply_scaling(self):
        service = PreprocessingService()
        X = np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]], dtype=np.float32)
        mean = np.array([1.0, 2.0, 3.0])
        scale = np.array([1.0, 2.0, 3.0])
        X_scaled = service.apply_scaling(X, mean, scale)
        expected = np.array([[0.0, 0.0, 0.0], [3.0, 1.5, 1.0]], dtype=np.float32)
        assert np.allclose(X_scaled, expected)


class TestSchemas:
    def test_prediction_request_valid(self):
        req = PredictionRequest(
            features={"feature1": 1.0, "feature2": 2.0},
            configuration="33"
        )
        assert req.configuration == "33"

    def test_prediction_request_invalid_config(self):
        with pytest.raises(ValueError):
            PredictionRequest(
                features={"feature1": 1.0},
                configuration="99"
            )

    def test_prediction_request_nan_feature(self):
        with pytest.raises(ValueError):
            PredictionRequest(
                features={"feature1": float("nan")},
                configuration="33"
            )

    def test_batch_prediction_request_valid(self):
        req = BatchPredictionRequest(
            records=[
                PredictionRequest(features={"f1": 1.0}, configuration="33"),
                PredictionRequest(features={"f1": 2.0}, configuration="33")
            ]
        )
        assert len(req.records) == 2

    def test_batch_prediction_request_empty(self):
        with pytest.raises(ValueError):
            BatchPredictionRequest(records=[])


class TestModelLoader:
    def test_model_loader_init(self, tmp_path):
        loader = ModelLoader(tmp_path)
        assert loader.models_dir == tmp_path
        assert loader._models == {}

    def test_is_loaded_false_initially(self, tmp_path):
        loader = ModelLoader(tmp_path)
        assert loader.is_loaded("33") == False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
