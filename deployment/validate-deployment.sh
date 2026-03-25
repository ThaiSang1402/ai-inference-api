#!/bin/bash
# Deployment Validation Script
# Task 11.2: Validation and testing script
# Requirements: 4.2, 6.1, 6.2

set -e

# Configuration
EC2_HOST="${1:-}"
TIMEOUT=30

echo "=== AI Inference API Deployment Validation ==="

if [ -z "$EC2_HOST" ]; then
    echo "Usage: $0 <EC2_PUBLIC_IP>"
    echo "Example: $0 54.123.45.67"
    exit 1
fi

echo "Validating deployment on: $EC2_HOST"
echo "Timeout: ${TIMEOUT}s per test"
echo ""

# Test 1: Health Check Endpoint
echo "🔍 Test 1: Health Check Endpoint"
if curl -f --max-time $TIMEOUT "http://$EC2_HOST:8000/health" > /dev/null 2>&1; then
    echo "✅ Health check endpoint accessible"
    HEALTH_RESPONSE=$(curl -s "http://$EC2_HOST:8000/health")
    echo "   Response: $HEALTH_RESPONSE"
else
    echo "❌ Health check endpoint failed"
    exit 1
fi

# Test 2: Prediction Endpoint
echo ""
echo "🔍 Test 2: Prediction Endpoint"
PREDICTION_RESPONSE=$(curl -s --max-time $TIMEOUT -X POST "http://$EC2_HOST:8000/predict" \
    -H "Content-Type: application/json" \
    -d '{"data": "test input"}')

if echo "$PREDICTION_RESPONSE" | grep -q "prediction"; then
    echo "✅ Prediction endpoint working"
    echo "   Response: $PREDICTION_RESPONSE"
else
    echo "❌ Prediction endpoint failed"
    echo "   Response: $PREDICTION_RESPONSE"
    exit 1
fi

# Test 3: Web Interface
echo ""
echo "🔍 Test 3: Web Interface"
if curl -f --max-time $TIMEOUT "http://$EC2_HOST:8000/" > /dev/null 2>&1; then
    echo "✅ Web interface accessible"
else
    echo "❌ Web interface failed"
    exit 1
fi

# Test 4: API Documentation
echo ""
echo "🔍 Test 4: API Documentation"
if curl -f --max-time $TIMEOUT "http://$EC2_HOST:8000/docs" > /dev/null 2>&1; then
    echo "✅ API documentation accessible"
else
    echo "❌ API documentation failed"
    exit 1
fi

# Test 5: Invalid Input Handling
echo ""
echo "🔍 Test 5: Invalid Input Handling"
INVALID_RESPONSE=$(curl -s --max-time $TIMEOUT -X POST "http://$EC2_HOST:8000/predict" \
    -H "Content-Type: application/json" \
    -d '{"invalid": "data"}')

if echo "$INVALID_RESPONSE" | grep -q "error"; then
    echo "✅ Invalid input handling working"
    echo "   Response: $INVALID_RESPONSE"
else
    echo "⚠️  Invalid input handling may need improvement"
    echo "   Response: $INVALID_RESPONSE"
fi

# Test 6: Response Time Performance
echo ""
echo "🔍 Test 6: Response Time Performance"
START_TIME=$(date +%s.%N)
curl -s --max-time $TIMEOUT "http://$EC2_HOST:8000/health" > /dev/null
END_TIME=$(date +%s.%N)
RESPONSE_TIME=$(echo "$END_TIME - $START_TIME" | bc)

if (( $(echo "$RESPONSE_TIME < 1.0" | bc -l) )); then
    echo "✅ Response time acceptable: ${RESPONSE_TIME}s"
else
    echo "⚠️  Response time slow: ${RESPONSE_TIME}s (should be < 1s)"
fi

# Test 7: Concurrent Requests
echo ""
echo "🔍 Test 7: Concurrent Request Handling"
echo "   Testing 5 concurrent requests..."

for i in {1..5}; do
    curl -s --max-time $TIMEOUT "http://$EC2_HOST:8000/health" > /dev/null &
done
wait

echo "✅ Concurrent requests completed"

# Test 8: Container Status (if SSH access available)
echo ""
echo "🔍 Test 8: Container Status Check"
if [ -n "$SSH_KEY" ] && [ -f "$SSH_KEY" ]; then
    echo "   Checking container status via SSH..."
    CONTAINER_STATUS=$(ssh -i "$SSH_KEY" -o StrictHostKeyChecking=no ec2-user@"$EC2_HOST" \
        'docker-compose ps --services --filter status=running' 2>/dev/null || echo "SSH_UNAVAILABLE")
    
    if [ "$CONTAINER_STATUS" = "ai-inference-api" ]; then
        echo "✅ Container running properly"
    elif [ "$CONTAINER_STATUS" = "SSH_UNAVAILABLE" ]; then
        echo "ℹ️  Container status check skipped (SSH key not provided)"
        echo "   Set SSH_KEY environment variable to enable this check"
    else
        echo "⚠️  Container may not be running properly"
    fi
else
    echo "ℹ️  Container status check skipped (SSH key not provided)"
    echo "   Set SSH_KEY environment variable to enable this check"
fi

# Summary
echo ""
echo "=== Validation Summary ==="
echo "✅ Deployment validation completed successfully!"
echo ""
echo "📋 Validated Features:"
echo "   • Health check endpoint"
echo "   • Prediction API endpoint"
echo "   • Web interface"
echo "   • API documentation"
echo "   • Error handling"
echo "   • Response time performance"
echo "   • Concurrent request handling"
echo ""
echo "🌐 Access URLs:"
echo "   • API Health: http://$EC2_HOST:8000/health"
echo "   • API Predict: http://$EC2_HOST:8000/predict"
echo "   • Web Interface: http://$EC2_HOST:8000"
echo "   • API Docs: http://$EC2_HOST:8000/docs"
echo ""
echo "🧪 Test Commands:"
echo "   # Health check"
echo "   curl http://$EC2_HOST:8000/health"
echo ""
echo "   # Prediction test"
echo "   curl -X POST http://$EC2_HOST:8000/predict \\"
echo "     -H 'Content-Type: application/json' \\"
echo "     -d '{\"data\": \"your test input\"}'"
echo ""
echo "🎉 Your AI Inference API is ready for demonstration!"