# Malware Detection API - Backend

Production-ready Flask REST API for malware detection using deep learning models trained on the Alomari et al. (2023) methodology.

## Architecture

- **Framework**: Flask 3.0 with modular blueprint structure
- **ML Framework**: PyTorch 2.4
- **Model**: 6-layer Dense DNN (50 units each, ReLU) + 2-unit output
- **Configurations**: 5 feature sets (33, 27, 24, 21, 14 features)
- **Preprocessing**: StandardScaler fitted on training data only
- **Validation**: Pydantic v2 request schemas

## Project Structure

```
backend/
├── app/
│   ├── __init__.py          # Flask app factory
│   ├── config.py            # Configuration management
│   ├── routes/              # API endpoints
│   │   ├── health.py        # GET /api/health
│   │   ├── prediction.py    # POST /api/predict, POST /api/predict/batch
│   │   ├── model_info.py    # GET /api/model/info
│   │   ├── features.py      # GET /api/features
│   │   └── analytics.py     # GET /api/analytics
│   ├── services/
│   │   ├── model_loader.py  # Model loading and caching
│   │   ├── prediction_service.py  # Inference logic
│   │   └── preprocessing.py       # Feature scaling/validation
│   ├── schemas/
│   │   └── prediction_schema.py   # Pydantic request/response models
│   └── utils/
│       ├── errors.py        # Custom exceptions & handlers
│       └── logging.py       # Logging configuration
├── models/                  # Trained model artifacts (gitignored)
├── artifacts/               # Preprocessing & metadata (gitignored)
├── scripts/
│   └── train_models.py      # Training script
├── tests/                   # Pytest test suite
├── run.py                   # Entry point
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## API Endpoints

### Health & Info
- `GET /api/health` - API status, model availability, version
- `GET /api/model/info` - Architecture, frameworks, supported configs, metadata
- `GET /api/features` - Feature names and ordering for each configuration
- `GET /api/analytics` - Training metrics and evaluation results

### Prediction
- `POST /api/predict` - Single prediction
- `POST /api/predict/batch` - Batch predictions (max 1000 records)

## Quick Start

### 1. Install Dependencies
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Prepare Dataset
The training script requires the Kaggle malware dataset:
- Download from: https://www.kaggle.com/datasets/nsaravana/malware-detection
- File: `Malware dataset.csv` (100,000 rows × 35 columns)
- Place at project root or specify path via `--dataset`

### 3. Train Models
```bash
# Train all 5 configurations
python scripts/train_models.py --dataset "../Malware dataset.csv" --output models

# Custom training parameters
python scripts/train_models.py --dataset "../Malware dataset.csv" --epochs 20 --batch-size 100 --lr 0.001
```

This produces:
- `models/model_XX_features/model_XX_features.pt` - PyTorch state dict
- `models/model_XX_features/scaler_mean_XX.npy` - Scaler mean
- `models/model_XX_features/scaler_scale_XX.npy` - Scaler scale
- `models/model_XX_features/metadata_XX.json` - Model metadata
- `models/training_results.csv` - Evaluation metrics
- `models/model_registry.json` - Complete registry

### 4. Run API Server
```bash
# Development
cp .env.example .env
python run.py

# Production (with Gunicorn)
gunicorn -w 4 -b 0.0.0.0:5000 run:app
```

Server runs at `http://localhost:5000`

## API Usage Examples

### Single Prediction
```bash
curl -X POST http://localhost:5000/api/predict \
  -H "Content-Type: application/json" \
  -d '{
    "features": {
      "prio": 120,
      "static_prio": 120,
      "normal_prio": 120,
      "policy": 0,
      "vm_pgoff": 0,
      "task_size": 1048576,
      "cached_hole_size": 0,
      "mm_users": 1,
      "map_count": 65536,
      "hiwater_rss": 0,
      "nr_ptes": 0,
      "last_interval": 0,
      "min_flt": 100,
      "lock": 0,
      "cgtime": 0,
      "signal_nvcsw": 0,
      "usage_counter": 1
    },
    "configuration": "33"
  }'
```

Response:
```json
{
  "prediction": "benign",
  "class_id": 0,
  "confidence": 0.9998,
  "benign_probability": 0.9998,
  "malware_probability": 0.0002,
  "configuration": "33 features",
  "model_version": "33-features-v1"
}
```

### Batch Prediction
```bash
curl -X POST http://localhost:5000/api/predict/batch \
  -H "Content-Type: application/json" \
  -d '{
    "records": [
      {"features": {...}, "configuration": "33"},
      {"features": {...}, "configuration": "33"}
    ]
  }'
```

### Health Check
```bash
curl http://localhost:5000/api/health
```

## Supported Configurations

| Config | Features | Description |
|--------|----------|-------------|
| 33 | All predictors | Baseline (paper's full feature set) |
| 27 | Drop G1 | Remove context-switch/CPU-time counters |
| 24 | Drop G1+G2 | Add scheduling priority & memory-mapping |
| 21 | Drop G1+G2+G3 | Add involuntary switches, FS counters, reserved pages |
| 14 | Drop G1+G2+G3+G4 | Add user/session, time, VM summary counters |

## Model Artifacts

Each configuration saves:
- `model_XX_features.pt` - PyTorch state dict with architecture metadata
- `scaler_mean_XX.npy` / `scaler_scale_XX.npy` - StandardScaler parameters
- `metadata_XX.json` - Complete model metadata (features, metrics, config)

Models are loaded once at startup and cached for inference.

## Testing

```bash
# Run all tests
pytest tests/ -v

# With coverage
pytest tests/ --cov=app --cov-report=html
```

## Docker

```bash
# Build
docker build -t malware-detection-api .

# Run
docker run -p 5000:5000 \
  -v $(pwd)/models:/app/models \
  malware-detection-api
```

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| FLASK_ENV | development | Flask environment |
| DEBUG | true | Debug mode |
| SECRET_KEY | (required in prod) | Flask secret key |
| PORT | 5000 | Server port |
| CORS_ORIGINS | http://localhost:4200,... | Allowed CORS origins |

## Deployment

### Render / Similar Platforms
1. Set build command: `pip install -r requirements.txt`
2. Set start command: `gunicorn -w 4 -b 0.0.0.0:$PORT run:app`
3. Add environment variables
4. Mount model artifacts as persistent disk or include in Docker image

### Health Check
Configure platform health check to `GET /api/health`

## Security

- Input validation on all endpoints (Pydantic)
- Request size limits (16MB default)
- Safe error messages (no stack traces in production)
- CORS restricted to configured origins
- Models loaded with `weights_only=True`
- No filesystem paths exposed in responses
- No secrets in source code

## License

Research implementation for educational purposes. Based on Alomari et al. (2023), Symmetry 15(1), 123.
