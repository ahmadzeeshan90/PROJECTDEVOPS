from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, field_validator
from typing_extensions import Annotated


class PredictionRequest(BaseModel):
    features: Dict[str, float] = Field(
        ...,
        description="Feature values keyed by feature name",
        min_length=1
    )
    configuration: str = Field(
        ...,
        description="Model configuration (number of features)",
        pattern=r"^(33|27|24|21|14)$"
    )

    @field_validator("features")
    @classmethod
    def validate_features_not_empty(cls, v):
        if not v:
            raise ValueError("Features dictionary cannot be empty")
        return v

    @field_validator("features")
    @classmethod
    def validate_feature_values_numeric(cls, v):
        for key, value in v.items():
            if not isinstance(value, (int, float)):
                raise ValueError(f"Feature '{key}' must be numeric, got {type(value).__name__}")
            if isinstance(value, float) and (value != value or value == float('inf') or value == float('-inf')):
                raise ValueError(f"Feature '{key}' cannot be NaN or infinity")
        return v


class BatchPredictionRequest(BaseModel):
    records: List[PredictionRequest] = Field(
        ...,
        description="List of prediction requests",
        min_length=1,
        max_length=1000
    )


class PredictionResponse(BaseModel):
    prediction: str = Field(..., description="Predicted class label")
    class_id: int = Field(..., description="Predicted class ID (0=benign, 1=malware)")
    confidence: float = Field(..., description="Confidence score (max probability)", ge=0, le=1)
    benign_probability: float = Field(..., description="Probability of benign class", ge=0, le=1)
    malware_probability: float = Field(..., description="Probability of malware class", ge=0, le=1)
    configuration: str = Field(..., description="Model configuration used")
    model_version: str = Field(..., description="Model version identifier")


class BatchPredictionResponse(BaseModel):
    predictions: List[PredictionResponse]
    summary: Dict[str, Any] = Field(..., description="Aggregate statistics")


class HealthResponse(BaseModel):
    status: str
    version: str
    models_loaded: Dict[str, bool]
    model_configurations: List[str]


class ModelInfoResponse(BaseModel):
    architecture: Dict[str, Any]
    framework: str
    supported_configurations: List[str]
    input_features: Dict[str, List[str]]
    model_metadata: Dict[str, Any]


class FeaturesResponse(BaseModel):
    configurations: Dict[str, List[str]]
    feature_descriptions: Dict[str, str]


class AnalyticsResponse(BaseModel):
    scenarios: List[Dict[str, Any]]
    provenance: Dict[str, Any]
