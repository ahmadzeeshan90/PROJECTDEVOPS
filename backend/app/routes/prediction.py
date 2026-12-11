from flask import Blueprint, request, jsonify, current_app
from app.services.prediction_service import PredictionService
from app.schemas.prediction_schema import PredictionRequest, BatchPredictionRequest
from app.utils.errors import ValidationError

prediction_bp = Blueprint("prediction", __name__, url_prefix="/api")


@prediction_bp.route("/predict", methods=["POST"])
def predict():
    """Make a single malware prediction.
    ---
    tags:
      - Prediction
    summary: Make a single malware prediction
    description: Submit feature values for a single sample and get a malware/benign classification with probabilities
    requestBody:
      required: true
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/PredictionRequest'
    responses:
      200:
        description: Prediction successful
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/PredictionResponse'
      400:
        description: Invalid request format
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ErrorResponse'
      404:
        description: Model configuration not found
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ErrorResponse'
      422:
        description: Validation error (missing features, invalid values)
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ErrorResponse'
    """
    prediction_service = PredictionService()
    
    if not request.is_json:
        raise ValidationError("Request must be JSON")
    
    try:
        data = PredictionRequest(**request.get_json())
    except Exception as e:
        raise ValidationError(f"Invalid request format: {str(e)}")
    
    result = prediction_service.predict_single(data.features, data.configuration)
    return jsonify(result)


@prediction_bp.route("/predict/batch", methods=["POST"])
def predict_batch():
    """Make batch malware predictions.
    ---
    tags:
      - Prediction
    summary: Make batch malware predictions
    description: Submit multiple samples for prediction in a single request (max 1000 records). All records must use the same configuration.
    requestBody:
      required: true
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/BatchPredictionRequest'
    responses:
      200:
        description: Batch prediction successful
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/BatchPredictionResponse'
      400:
        description: Invalid request format
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ErrorResponse'
      404:
        description: Model configuration not found
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ErrorResponse'
      422:
        description: Validation error
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ErrorResponse'
    """
    prediction_service = PredictionService()
    
    if not request.is_json:
        raise ValidationError("Request must be JSON")
    
    try:
        data = BatchPredictionRequest(**request.get_json())
    except Exception as e:
        raise ValidationError(f"Invalid request format: {str(e)}")
    
    records = [r.features for r in data.records]
    configuration = data.records[0].configuration
    
    for i, record in enumerate(data.records):
        if record.configuration != configuration:
            raise ValidationError(
                f"Record {i} has different configuration: {record.configuration} (expected {configuration})"
            )
    
    result = prediction_service.predict_batch(records, configuration)
    return jsonify(result)
