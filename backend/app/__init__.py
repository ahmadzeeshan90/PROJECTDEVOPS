import os
import json
from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS

from app.config import config
from app.utils.logging import setup_logging
from app.utils.errors import register_error_handlers
from app.services.model_loader import init_model_loader


# OpenAPI/Swagger specification
OPENAPI_SPEC = {
    "openapi": "3.0.3",
    "info": {
        "title": "Malware Detection API",
        "description": "REST API for malware detection using deep learning models trained on the Alomari et al. (2023) methodology",
        "version": "1.0.0",
        "contact": {
            "name": "Malware Detection Research",
            "url": "https://github.com/Ahmad124-1/MALWARE-_-DETECTION-_-DEEP-LEARNING"
        }
    },
    "servers": [
        {"url": "http://localhost:5000", "description": "Development server"}
    ],
    "paths": {
        "/api/health": {
            "get": {
                "tags": ["Health"],
                "summary": "Check API health and model availability",
                "description": "Returns the API status, version, and which model configurations are loaded",
                "responses": {
                    "200": {
                        "description": "Health check successful",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/HealthResponse"}
                            }
                        }
                    }
                }
            }
        },
        "/api/model/info": {
            "get": {
                "tags": ["Model Information"],
                "summary": "Get detailed model information",
                "description": "Returns the model architecture, framework, supported configurations, and feature information",
                "responses": {
                    "200": {
                        "description": "Model information retrieved successfully",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/ModelInfoResponse"}
                            }
                        }
                    }
                }
            }
        },
        "/api/features": {
            "get": {
                "tags": ["Model Information"],
                "summary": "Get feature names and descriptions for each configuration",
                "description": "Returns the exact feature names and ordering for each supported model configuration, plus human-readable descriptions",
                "responses": {
                    "200": {
                        "description": "Feature information retrieved successfully",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/FeaturesResponse"}
                            }
                        }
                    }
                }
            }
        },
        "/api/analytics": {
            "get": {
                "tags": ["Analytics"],
                "summary": "Get training metrics and evaluation results",
                "description": "Returns the measured performance metrics (accuracy, precision, recall, F1, ROC-AUC) for each feature configuration from local training runs",
                "responses": {
                    "200": {
                        "description": "Analytics retrieved successfully",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/AnalyticsResponse"}
                            }
                        }
                    }
                }
            }
        },
        "/api/predict": {
            "post": {
                "tags": ["Prediction"],
                "summary": "Make a single malware prediction",
                "description": "Submit feature values for a single sample and get a malware/benign classification with probabilities",
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {"$ref": "#/components/schemas/PredictionRequest"}
                        }
                    }
                },
                "responses": {
                    "200": {
                        "description": "Prediction successful",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/PredictionResponse"}
                            }
                        }
                    },
                    "400": {"description": "Invalid request format", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/ErrorResponse"}}}},
                    "404": {"description": "Model configuration not found", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/ErrorResponse"}}}},
                    "422": {"description": "Validation error (missing features, invalid values)", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/ErrorResponse"}}}}
                }
            }
        },
        "/api/predict/batch": {
            "post": {
                "tags": ["Prediction"],
                "summary": "Make batch malware predictions",
                "description": "Submit multiple samples for prediction in a single request (max 1000 records). All records must use the same configuration.",
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {"$ref": "#/components/schemas/BatchPredictionRequest"}
                        }
                    }
                },
                "responses": {
                    "200": {
                        "description": "Batch prediction successful",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/BatchPredictionResponse"}
                            }
                        }
                    },
                    "400": {"description": "Invalid request format", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/ErrorResponse"}}}},
                    "404": {"description": "Model configuration not found", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/ErrorResponse"}}}},
                    "422": {"description": "Validation error", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/ErrorResponse"}}}}
                }
            }
        }
    },
    "components": {
        "schemas": {
            "PredictionRequest": {
                "type": "object",
                "required": ["features", "configuration"],
                "properties": {
                    "features": {
                        "type": "object",
                        "description": "Feature values keyed by feature name",
                        "additionalProperties": {"type": "number"},
                        "example": {
                            "prio": 120,
                            "static_prio": 120,
                            "normal_prio": 120,
                            "policy": 0,
                            "vm_pgoff": 0,
                            "task_size": 1048576
                        }
                    },
                    "configuration": {
                        "type": "string",
                        "enum": ["33", "27", "24", "21", "14"],
                        "description": "Model configuration (number of features)"
                    }
                }
            },
            "BatchPredictionRequest": {
                "type": "object",
                "required": ["records"],
                "properties": {
                    "records": {
                        "type": "array",
                        "items": {"$ref": "#/components/schemas/PredictionRequest"},
                        "maxItems": 1000
                    }
                }
            },
            "PredictionResponse": {
                "type": "object",
                "properties": {
                    "prediction": {"type": "string", "enum": ["benign", "malware"]},
                    "class_id": {"type": "integer", "enum": [0, 1]},
                    "confidence": {"type": "number", "minimum": 0, "maximum": 1},
                    "benign_probability": {"type": "number", "minimum": 0, "maximum": 1},
                    "malware_probability": {"type": "number", "minimum": 0, "maximum": 1},
                    "configuration": {"type": "string"},
                    "model_version": {"type": "string"}
                }
            },
            "BatchPredictionResponse": {
                "type": "object",
                "properties": {
                    "predictions": {"type": "array", "items": {"$ref": "#/components/schemas/PredictionResponse"}},
                    "summary": {
                        "type": "object",
                        "properties": {
                            "total_records": {"type": "integer"},
                            "benign_predictions": {"type": "integer"},
                            "malware_predictions": {"type": "integer"},
                            "average_confidence": {"type": "number"},
                            "configuration": {"type": "string"}
                        }
                    }
                }
            },
            "HealthResponse": {
                "type": "object",
                "properties": {
                    "status": {"type": "string", "enum": ["healthy", "degraded"]},
                    "version": {"type": "string"},
                    "models_loaded": {"type": "object", "additionalProperties": {"type": "boolean"}},
                    "model_configurations": {"type": "array", "items": {"type": "string"}}
                }
            },
            "ModelInfoResponse": {
                "type": "object",
                "properties": {
                    "architecture": {"type": "object"},
                    "framework": {"type": "string"},
                    "supported_configurations": {"type": "array", "items": {"type": "string"}},
                    "input_features": {"type": "object"},
                    "model_metadata": {"type": "object"}
                }
            },
            "FeaturesResponse": {
                "type": "object",
                "properties": {
                    "configurations": {"type": "object"},
                    "feature_descriptions": {"type": "object"}
                }
            },
            "AnalyticsResponse": {
                "type": "object",
                "properties": {
                    "scenarios": {"type": "array"},
                    "provenance": {"type": "object"}
                }
            },
            "ErrorResponse": {
                "type": "object",
                "properties": {
                    "error": {
                        "type": "object",
                        "properties": {
                            "code": {"type": "string"},
                            "message": {"type": "string"},
                            "details": {"type": "object"}
                        }
                    }
                }
            }
        }
    }
}

# Swagger UI HTML template
SWAGGER_UI_HTML = '''
<!DOCTYPE html>
<html>
<head>
    <title>Malware Detection API - Swagger UI</title>
    <link rel="stylesheet" type="text/css" href="https://unpkg.com/swagger-ui-dist@5.9.0/swagger-ui.css" />
    <style>
        html { box-sizing: border-box; overflow: -moz-scrollbars-vertical; overflow-y: scroll; }
        *, *:before, *:after { box-sizing: inherit; }
        body { margin: 0; background: #fafafa; }
    </style>
</head>
<body>
    <div id="swagger-ui"></div>
    <script src="https://unpkg.com/swagger-ui-dist@5.9.0/swagger-ui-bundle.js"></script>
    <script src="https://unpkg.com/swagger-ui-dist@5.9.0/swagger-ui-standalone-preset.js"></script>
    <script>
        window.onload = function() {
            const ui = SwaggerUIBundle({
                url: '/api/openapi.json',
                dom_id: '#swagger-ui',
                deepLinking: true,
                presets: [
                    SwaggerUIBundle.presets.apis,
                    SwaggerUIStandalonePreset
                ],
                plugins: [
                    SwaggerUIBundle.plugins.DownloadUrl
                ],
                layout: "StandaloneLayout"
            });
            window.ui = ui;
        };
    </script>
</body>
</html>
'''


def create_app(config_name: str = None):
    if config_name is None:
        config_name = os.getenv("FLASK_ENV", "development")
    
    # Allow explicit config_name to override environment
    if config_name not in config:
        config_name = os.getenv("FLASK_ENV", "development")
    
    app = Flask(__name__)
    cfg = config[config_name]
    # Instantiate config class if it's a class (not an instance)
    if isinstance(cfg, type):
        cfg = cfg()
    app.config.from_object(cfg)
    
    setup_logging(app)
    register_error_handlers(app)
    
    CORS(app, origins=app.config["CORS_ORIGINS"])
    
    # OpenAPI spec endpoint
    @app.route("/api/openapi.json")
    def openapi_spec():
        return jsonify(OPENAPI_SPEC)
    
    # Swagger UI endpoint
    @app.route("/apidocs/")
    @app.route("/apidocs")
    def swagger_ui():
        return SWAGGER_UI_HTML
    
    from app.routes import health, prediction
    
    app.register_blueprint(health.health_bp)
    app.register_blueprint(prediction.prediction_bp)
    
    with app.app_context():
        init_model_loader(app)
    
    return app
