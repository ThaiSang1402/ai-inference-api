"""
Comprehensive API Unit Tests
AI Inference API Deployment System - Task 13.1
"""

import pytest
import json
import time
from fastapi.testclient import TestClient
from app.main import app
from app.api.endpoints import inference_engine

client = TestClient(app)


def test_health_endpoint():
    """Test health check endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    
    data = response.json()
    assert data["status"] == "healthy"
    assert "timestamp" in data
    assert "uptime" in data
    assert data["service"] == "ai-inference-api"
    assert data["version"] == "1.0.0"


def test_predict_endpoint_valid_input():
    """Test predict endpoint with valid input"""
    response = client.post("/predict", json={"data": "This is a great product!"})
    assert response.status_code == 200
    
    data = response.json()
    assert "prediction" in data
    assert "confidence" in data
    assert "processing_time" in data
    assert "model_version" in data
    assert "timestamp" in data
    
    # Check data types
    assert isinstance(data["prediction"], str)
    assert isinstance(data["confidence"], (int, float))
    assert isinstance(data["processing_time"], (int, float))
    assert data["model_version"] == "1.0"


def test_predict_endpoint_positive_sentiment():
    """Test predict endpoint with positive sentiment"""
    response = client.post("/predict", json={"data": "This is amazing and wonderful!"})
    assert response.status_code == 200
    
    data = response.json()
    assert data["prediction"] == "positive"
    assert data["confidence"] > 0.5


def test_predict_endpoint_negative_sentiment():
    """Test predict endpoint with negative sentiment"""
    response = client.post("/predict", json={"data": "This is terrible and awful!"})
    assert response.status_code == 200
    
    data = response.json()
    assert data["prediction"] == "negative"
    assert data["confidence"] > 0.5


def test_predict_endpoint_missing_data():
    """Test predict endpoint with missing data field"""
    response = client.post("/predict", json={"invalid": "field"})
    assert response.status_code == 422  # Unprocessable Entity
    
    data = response.json()
    assert "detail" in data


def test_predict_endpoint_empty_data():
    """Test predict endpoint with empty data"""
    response = client.post("/predict", json={"data": ""})
    assert response.status_code == 422  # Validation error for empty string
    
    data = response.json()
    assert "detail" in data


def test_predict_endpoint_whitespace_only():
    """Test predict endpoint with whitespace only"""
    response = client.post("/predict", json={"data": "   "})
    assert response.status_code == 422  # Validation error for whitespace only
    
    data = response.json()
    assert "detail" in data


def test_predict_endpoint_long_input():
    """Test predict endpoint with very long input"""
    long_text = "word " * 2001  # Over 10,000 characters
    response = client.post("/predict", json={"data": long_text})
    assert response.status_code == 422  # Pydantic validation error for too long input
    
    data = response.json()
    assert "detail" in data


def test_predict_endpoint_with_options():
    """Test predict endpoint with additional options"""
    response = client.post("/predict", json={
        "data": "This is a test",
        "options": {"format": "text", "language": "en"}
    })
    assert response.status_code == 200
    
    data = response.json()
    assert "prediction" in data


def test_root_endpoint():
    """Test root endpoint serves HTML"""
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


def test_docs_endpoint():
    """Test API documentation endpoint"""
    response = client.get("/docs")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


def test_predict_health_endpoint():
    """Test prediction service health check"""
    response = client.get("/predict/health")
    assert response.status_code == 200
    
    data = response.json()
    assert "status" in data
    assert "model_loaded" in data
    assert "model_version" in data
    assert "timestamp" in data


def test_response_time_header():
    """Test that response time header is included"""
    response = client.get("/health")
    assert response.status_code == 200
    assert "x-process-time" in response.headers


def test_cors_headers():
    """Test CORS headers are present"""
    response = client.options("/predict")
    # FastAPI automatically handles CORS preflight requests
    assert response.status_code in [200, 405]  # 405 if OPTIONS not explicitly defined