#!/usr/bin/env python3
"""
Logging and Monitoring Demo Script
AI Inference API Deployment System

This script demonstrates the comprehensive logging and monitoring features
implemented for task 9.
"""

import sys
import json
import time
sys.path.append('.')

from app.main import app
from fastapi.testclient import TestClient

def main():
    """Demonstrate comprehensive logging and monitoring features"""
    print("=== AI Inference API Logging and Monitoring Demo ===\n")
    
    client = TestClient(app)
    
    print("1. Testing Health Check Endpoint (with structured logging)...")
    response = client.get("/health")
    print(f"   Status: {response.status_code}")
    print(f"   Response: {json.dumps(response.json(), indent=2)}")
    print()
    
    print("2. Testing Successful Prediction (with comprehensive request/response logging)...")
    response = client.post("/predict", json={"data": "This is an amazing product!"})
    print(f"   Status: {response.status_code}")
    print(f"   Response: {json.dumps(response.json(), indent=2)}")
    print()
    
    print("3. Testing Validation Error (with detailed error logging)...")
    response = client.post("/predict", json={"data": ""})
    print(f"   Status: {response.status_code}")
    print(f"   Error Response: {json.dumps(response.json(), indent=2)}")
    print()
    
    print("4. Testing Input Sanitization (with security logging)...")
    response = client.post("/predict", json={"data": "<script>alert('xss')</script>This is a test"})
    print(f"   Status: {response.status_code}")
    if response.status_code == 200:
        print(f"   Sanitized Response: {json.dumps(response.json(), indent=2)}")
    print()
    
    print("5. Testing Prediction Service Health Check...")
    response = client.get("/predict/health")
    print(f"   Status: {response.status_code}")
    print(f"   Health Status: {json.dumps(response.json(), indent=2)}")
    print()
    
    print("6. Testing Response Time Headers...")
    response = client.get("/health")
    print(f"   X-Process-Time: {response.headers.get('x-process-time', 'Not found')}")
    print(f"   X-Request-ID: {response.headers.get('x-request-id', 'Not found')}")
    print()
    
    print("=== Demo Complete ===")
    print("\nCheck the 'api.log' file to see:")
    print("- Structured JSON logging for all requests and responses")
    print("- Request IDs for tracing")
    print("- Response times and performance metrics")
    print("- Client IP addresses and user agents")
    print("- Detailed error information with stack traces")
    print("- Input sanitization and security logging")
    print("- Model prediction details and confidence scores")

if __name__ == "__main__":
    main()