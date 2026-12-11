import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Observable, throwError } from 'rxjs';
import { catchError, map } from 'rxjs/operators';
import { environment } from '../../environments/environment';

export interface PredictionRequest {
  features: Record<string, number>;
  configuration: string;
}

export interface BatchPredictionRequest {
  records: PredictionRequest[];
}

export interface PredictionResponse {
  prediction: string;
  class_id: number;
  confidence: number;
  benign_probability: number;
  malware_probability: number;
  configuration: string;
  model_version: string;
}

export interface BatchPredictionResponse {
  predictions: PredictionResponse[];
  summary: {
    total_records: number;
    benign_predictions: number;
    malware_predictions: number;
    average_confidence: number;
    configuration: string;
  };
}

export interface HealthResponse {
  status: string;
  version: string;
  models_loaded: Record<string, boolean>;
  model_configurations: string[];
}

export interface ModelInfoResponse {
  architecture: {
    type: string;
    description: string;
    hidden_layers: number;
    hidden_units: number;
    output_units: number;
    activation: string;
    output_activation: string;
  };
  framework: string;
  supported_configurations: string[];
  input_features: Record<string, string[]>;
  model_metadata: Record<string, any>;
}

export interface FeaturesResponse {
  configurations: Record<string, string[]>;
  feature_descriptions: Record<string, string>;
}

export interface AnalyticsResponse {
  scenarios: Array<{
    scenario: string;
    n_features: number;
    test_metrics: Record<string, number>;
    confusion_matrix: Record<string, number>;
    feature_names: string[];
  }>;
  provenance: Record<string, any>;
}

@Injectable({ providedIn: 'root' })
export class ApiService {
  private readonly http = inject(HttpClient);
  private readonly baseUrl = environment.apiUrl;

  private handleError(error: HttpErrorResponse): Observable<never> {
    let message = 'An unknown error occurred';
    if (error.error instanceof ErrorEvent) {
      message = `Client error: ${error.error.message}`;
    } else {
      message = error.error?.error?.message || `Server error: ${error.status} ${error.statusText}`;
    }
    return throwError(() => new Error(message));
  }

  health(): Observable<HealthResponse> {
    return this.http.get<HealthResponse>(`${this.baseUrl}/api/health`).pipe(
      catchError(this.handleError)
    );
  }

  modelInfo(): Observable<ModelInfoResponse> {
    return this.http.get<ModelInfoResponse>(`${this.baseUrl}/api/model/info`).pipe(
      catchError(this.handleError)
    );
  }

  features(): Observable<FeaturesResponse> {
    return this.http.get<FeaturesResponse>(`${this.baseUrl}/api/features`).pipe(
      catchError(this.handleError)
    );
  }

  analytics(): Observable<AnalyticsResponse> {
    return this.http.get<AnalyticsResponse>(`${this.baseUrl}/api/analytics`).pipe(
      catchError(this.handleError)
    );
  }

  predict(request: PredictionRequest): Observable<PredictionResponse> {
    return this.http.post<PredictionResponse>(`${this.baseUrl}/api/predict`, request).pipe(
      catchError(this.handleError)
    );
  }

  predictBatch(request: BatchPredictionRequest): Observable<BatchPredictionResponse> {
    return this.http.post<BatchPredictionResponse>(`${this.baseUrl}/api/predict/batch`, request).pipe(
      catchError(this.handleError)
    );
  }
}
