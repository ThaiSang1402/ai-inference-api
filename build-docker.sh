#!/bin/bash
# Build script for AI Inference API Docker container
# Task 8: Docker containerization build script

set -e

echo "Building AI Inference API Docker container..."

# Build the Docker image
docker build -t ai-inference-api:latest .

echo "Docker image built successfully!"

# Test the container
echo "Testing container startup..."
docker run -d --name ai-inference-api-test -p 8000:8000 ai-inference-api:latest

# Wait for container to start
echo "Waiting for container to start..."
sleep 10

# Test health endpoint
echo "Testing health endpoint..."
curl -f http://localhost:8000/health || {
    echo "Health check failed!"
    docker logs ai-inference-api-test
    docker stop ai-inference-api-test
    docker rm ai-inference-api-test
    exit 1
}

echo "Container test successful!"

# Clean up test container
docker stop ai-inference-api-test
docker rm ai-inference-api-test

echo "Build and test completed successfully!"
echo "To run the container: docker run -p 8000:8000 ai-inference-api:latest"
echo "Or use docker-compose: docker-compose up"