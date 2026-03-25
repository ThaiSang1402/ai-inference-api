#!/bin/bash
# Upload application and start services on EC2
# Task 11.1: Upload and deployment automation
# Requirements: 4.3, 4.4

set -e

# Configuration - Update these values
EC2_HOST=""  # EC2 public IP or hostname
KEY_FILE=""  # Path to your private key file
LOCAL_PROJECT_DIR="../"  # Path to project directory (relative to deployment folder)

echo "=== Upload and Start AI Inference API ==="

# Check configuration
if [ -z "$EC2_HOST" ]; then
    echo "Error: Please set EC2_HOST variable with your EC2 instance IP"
    echo "Usage: EC2_HOST=1.2.3.4 KEY_FILE=~/.ssh/mykey.pem ./upload-and-start.sh"
    exit 1
fi

if [ -z "$KEY_FILE" ]; then
    echo "Error: Please set KEY_FILE variable with path to your private key"
    echo "Usage: EC2_HOST=1.2.3.4 KEY_FILE=~/.ssh/mykey.pem ./upload-and-start.sh"
    exit 1
fi

if [ ! -f "$KEY_FILE" ]; then
    echo "Error: Key file not found: $KEY_FILE"
    exit 1
fi

echo "Uploading to: $EC2_HOST"
echo "Using key: $KEY_FILE"

# Create temporary deployment package
echo "Creating deployment package..."
TEMP_DIR=$(mktemp -d)
cp -r "$LOCAL_PROJECT_DIR"/* "$TEMP_DIR/"

# Remove unnecessary files for deployment
rm -rf "$TEMP_DIR"/.pytest_cache
rm -rf "$TEMP_DIR"/tests/__pycache__
rm -rf "$TEMP_DIR"/app/__pycache__
rm -f "$TEMP_DIR"/*.log

# Create deployment-specific docker-compose.yml
cat > "$TEMP_DIR/docker-compose.yml" << 'EOF'
version: '3.8'

services:
  ai-inference-api:
    build:
      context: .
      dockerfile: Dockerfile
      target: production
    container_name: ai-inference-api
    ports:
      - "8000:8000"
    environment:
      - PYTHONPATH=/app
      - LOG_LEVEL=INFO
      - ENVIRONMENT=production
    volumes:
      - ./logs:/app/logs
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "python", "-c", "import requests; requests.get('http://localhost:8000/health', timeout=5)"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 30s

networks:
  default:
    driver: bridge

volumes:
  logs:
    driver: local
EOF

# Upload files to EC2
echo "Uploading application files..."
rsync -avz -e "ssh -i $KEY_FILE -o StrictHostKeyChecking=no" \
    --exclude='.git' \
    --exclude='__pycache__' \
    --exclude='*.pyc' \
    --exclude='.pytest_cache' \
    "$TEMP_DIR/" ec2-user@"$EC2_HOST":/home/ec2-user/ai-inference-api/

# Clean up temporary directory
rm -rf "$TEMP_DIR"

# Execute deployment commands on EC2
echo "Building and starting application on EC2..."
ssh -i "$KEY_FILE" -o StrictHostKeyChecking=no ec2-user@"$EC2_HOST" << 'REMOTE_COMMANDS'
cd /home/ec2-user/ai-inference-api

# Ensure Docker is running
sudo systemctl start docker

# Build the Docker image
echo "Building Docker image..."
docker-compose build

# Stop any existing containers
echo "Stopping existing containers..."
docker-compose down || true

# Start the application
echo "Starting AI Inference API..."
docker-compose up -d

# Wait for container to be healthy
echo "Waiting for application to be ready..."
sleep 30

# Check if container is running
if docker-compose ps | grep -q "Up"; then
    echo "✓ Container is running"
else
    echo "✗ Container failed to start"
    docker-compose logs
    exit 1
fi

# Test health endpoint
echo "Testing health endpoint..."
if curl -f http://localhost:8000/health; then
    echo "✓ Health check passed"
else
    echo "✗ Health check failed"
    docker-compose logs
    exit 1
fi

# Enable auto-start service
echo "Enabling auto-start service..."
sudo systemctl enable ai-inference-api.service
sudo systemctl start ai-inference-api.service

echo "Deployment completed successfully!"
REMOTE_COMMANDS

# Get final status
echo ""
echo "=== Deployment Status ==="
PUBLIC_IP=$(ssh -i "$KEY_FILE" -o StrictHostKeyChecking=no ec2-user@"$EC2_HOST" 'curl -s http://169.254.169.254/latest/meta-data/public-ipv4')

echo "✓ Application deployed successfully!"
echo "✓ API URL: http://$PUBLIC_IP:8000"
echo "✓ Health Check: http://$PUBLIC_IP:8000/health"
echo "✓ API Documentation: http://$PUBLIC_IP:8000/docs"
echo "✓ Web Interface: http://$PUBLIC_IP:8000"
echo ""
echo "Test the API:"
echo "curl -X POST http://$PUBLIC_IP:8000/predict -H 'Content-Type: application/json' -d '{\"data\": \"test input\"}'"
echo ""
echo "To check logs:"
echo "ssh -i $KEY_FILE ec2-user@$EC2_HOST 'cd ai-inference-api && docker-compose logs -f'"