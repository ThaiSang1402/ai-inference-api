@echo off
REM Build script for AI Inference API Docker container (Windows)
REM Task 8: Docker containerization build script

echo Building AI Inference API Docker container...

REM Build the Docker image
docker build -t ai-inference-api:latest .
if %errorlevel% neq 0 (
    echo Docker build failed!
    exit /b 1
)

echo Docker image built successfully!

REM Test the container
echo Testing container startup...
docker run -d --name ai-inference-api-test -p 8000:8000 ai-inference-api:latest

REM Wait for container to start
echo Waiting for container to start...
timeout /t 10 /nobreak > nul

REM Test health endpoint
echo Testing health endpoint...
curl -f http://localhost:8000/health
if %errorlevel% neq 0 (
    echo Health check failed!
    docker logs ai-inference-api-test
    docker stop ai-inference-api-test
    docker rm ai-inference-api-test
    exit /b 1
)

echo Container test successful!

REM Clean up test container
docker stop ai-inference-api-test
docker rm ai-inference-api-test

echo Build and test completed successfully!
echo To run the container: docker run -p 8000:8000 ai-inference-api:latest
echo Or use docker-compose: docker-compose up