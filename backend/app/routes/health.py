from flask import Blueprint, request, jsonify, current_app
from app.services.prediction_service import PredictionService
from app.utils.errors import ValidationError

health_bp = Blueprint("health", __name__, url_prefix="/api")


@health_bp.route("/health", methods=["GET"])
def health_check():
    """Check API health and model availability.
    ---
    tags:
      - Health
    summary: Check API health and model availability
    description: Returns the API status, version, and which model configurations are loaded
    responses:
      200:
        description: Health check successful
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/HealthResponse'
    """
    prediction_service = PredictionService()
    loaded_configs = prediction_service.model_loader.get_loaded_configurations()
    all_configs = current_app.config["SUPPORTED_CONFIGURATIONS"]
    
    models_status = {f"{c} features": c in loaded_configs for c in all_configs}
    
    return jsonify({
        "status": "healthy" if all(models_status.values()) else "degraded",
        "version": current_app.config["API_VERSION"],
        "models_loaded": models_status,
        "model_configurations": [f"{c} features" for c in all_configs]
    })


@health_bp.route("/model/info", methods=["GET"])
def model_info():
    """Get detailed model information.
    ---
    tags:
      - Model Information
    summary: Get detailed model information
    description: Returns the model architecture, framework, supported configurations, and feature information
    responses:
      200:
        description: Model information retrieved successfully
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ModelInfoResponse'
    """
    prediction_service = PredictionService()
    info = prediction_service.get_model_info()
    return jsonify(info)


@health_bp.route("/features", methods=["GET"])
def features():
    """Get feature names and descriptions for each configuration.
    ---
    tags:
      - Model Information
    summary: Get feature names and descriptions for each configuration
    description: Returns the exact feature names and ordering for each supported model configuration, plus human-readable descriptions
    responses:
      200:
        description: Feature information retrieved successfully
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/FeaturesResponse'
    """
    prediction_service = PredictionService()
    info = prediction_service.get_features_info()
    return jsonify(info)


@health_bp.route("/analytics", methods=["GET"])
def analytics():
    """Get training metrics and evaluation results.
    ---
    tags:
      - Analytics
    summary: Get training metrics and evaluation results
    description: Returns the measured performance metrics (accuracy, precision, recall, F1, ROC-AUC) for each feature configuration from local training runs
    responses:
      200:
        description: Analytics retrieved successfully
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/AnalyticsResponse'
    """
    prediction_service = PredictionService()
    info = prediction_service.get_analytics()
    return jsonify(info)
