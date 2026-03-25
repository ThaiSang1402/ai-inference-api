# Docker Containerization Guide

## Overview

This document provides comprehensive instructions for building, running, and deploying the AI Inference API using Docker containers.

## Prerequisites

- Docker Engine 20.10+ installed
- Docker Compose 2.0+ installed
- At least 1GB available RAM
- Port 8000 available on host system

## Quick Start

### Option 1: Using Docker Compose (Recommended for Development)

```bash
# Start the application
docker-compose up -d

# View logs
docker-compose logs -f

# Stop the application
docker-compose down
```

### Option 2: Using Docker Build and Run

```bash
# Build the image
docker build -t ai-inference-api:latest .

# Run the container
docker run -d -p 8000:8000 --name ai-inference-api ai-inference-api:latest

# View logs
docker logs -f ai-inference-api

# Stop and remove container
docker stop ai-inference-api
docker rm ai-inference-api
```

### Option 3: Using Build Scripts

**Linux/macOS:**
```bash
chmod +x build-docker.sh
./build-docker.sh
```

**Windows:**
```cmd
build-docker.bat
```

## Container Specifications

### Base Image
- **Image**: `python:3.9-slim`
- **Multi-stage build**: Optimized for production
- **Size**: ~150MB (optimized)

### Security Features
- **Non-root user**: Runs as `appuser` (UID 1000)
- **Minimal attack surface**: Only necessary packages installed
- **Input sanitization**: All inputs validated and sanitized
- **Rate limiting**: Built-in request rate limiting

### Resource Requirements
- **Memory**: 512MB recommended, 256MB minimum
- **CPU**: 0.5 cores recommended
- **Disk**: 1GB for container and logs
- **Network**: Port 8000 exposed

### Health Check
- **Endpoint**: `GET /health`
- **Interval**: 30 seconds
- **Timeout**: 10 seconds
- **Retries**: 3 attempts
- **Start period**: 30 seconds

## Configuration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `PYTHONPATH` | `/app` | Python module path |
| `LOG_LEVEL` | `INFO` | Logging level |
| `ENVIRONMENT` | `production` | Runtime environment |

### Volume Mounts

| Host Path | Container Path | Purpose |
|-----------|----------------|---------|
| `./logs` | `/app/logs` | Application logs |
| `./app` | `/app/app` | Source code (dev only) |

## Production Deployment

### Docker Compose for Production

```yaml
version: '3.8'
services:
  ai-inference-api:
    image: ai-inference-api:latest
    ports:
      - "8000:8000"
    environment:
      - ENVIRONMENT=production
      - LOG_LEVEL=INFO
    restart: unless-stopped
    deploy:
      resources:
        limits:
          memory: 512M
          cpus: '0.5'
        reservations:
          memory: 256M
          cpus: '0.25'
```

### AWS EC2 Deployment

1. **Install Docker on EC2:**
```bash
sudo yum update -y
sudo yum install -y docker
sudo service docker start
sudo usermod -a -G docker ec2-user
```

2. **Deploy Container:**
```bash
# Pull or build image
docker build -t ai-inference-api:latest .

# Run container with restart policy
docker run -d \
  --name ai-inference-api \
  --restart unless-stopped \
  -p 8000:8000 \
  ai-inference-api:latest
```

3. **Configure Security Group:**
- Allow inbound traffic on port 8000 (HTTP)
- Allow inbound traffic on port 22 (SSH)
- Restrict source IPs as needed

## Monitoring and Logging

### Container Logs
```bash
# View real-time logs
docker logs -f ai-inference-api

# View last 100 lines
docker logs --tail 100 ai-inference-api

# Export logs to file
docker logs ai-inference-api > api-logs.txt
```

### Health Monitoring
```bash
# Check container health
docker inspect --format='{{.State.Health.Status}}' ai-inference-api

# Manual health check
curl http://localhost:8000/health
```

### Performance Monitoring
```bash
# Container resource usage
docker stats ai-inference-api

# Container processes
docker exec ai-inference-api ps aux
```

## Troubleshooting

### Common Issues

**Container won't start:**
```bash
# Check container logs
docker logs ai-inference-api

# Check if port is available
netstat -tulpn | grep 8000

# Verify image exists
docker images | grep ai-inference-api
```

**Health check failing:**
```bash
# Test health endpoint manually
docker exec ai-inference-api curl http://localhost:8000/health

# Check application logs
docker logs ai-inference-api | grep ERROR
```

**Performance issues:**
```bash
# Check resource usage
docker stats ai-inference-api

# Increase memory limit
docker run -m 1g -p 8000:8000 ai-inference-api:latest
```

### Debug Mode

Run container in debug mode:
```bash
docker run -it --rm -p 8000:8000 \
  -e LOG_LEVEL=DEBUG \
  ai-inference-api:latest
```

## Development

### Development with Hot Reload

```yaml
# docker-compose.override.yml
version: '3.8'
services:
  ai-inference-api:
    volumes:
      - ./app:/app/app:ro
    environment:
      - ENVIRONMENT=development
      - LOG_LEVEL=DEBUG
    command: ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
```

### Building for Different Architectures

```bash
# Build for ARM64 (Apple Silicon)
docker buildx build --platform linux/arm64 -t ai-inference-api:arm64 .

# Build for AMD64 (Intel/AMD)
docker buildx build --platform linux/amd64 -t ai-inference-api:amd64 .

# Multi-platform build
docker buildx build --platform linux/amd64,linux/arm64 -t ai-inference-api:latest .
```

## Security Considerations

### Container Security
- Runs as non-root user (appuser)
- Minimal base image (python:3.9-slim)
- No unnecessary packages installed
- Input validation and sanitization
- Rate limiting enabled

### Network Security
- Only port 8000 exposed
- Use HTTPS in production
- Configure firewall rules
- Monitor access logs

### Data Security
- No sensitive data in container
- Logs are sanitized
- Error messages don't leak information
- Use secrets management for production

## Performance Optimization

### Image Size Optimization
- Multi-stage build reduces image size
- .dockerignore excludes unnecessary files
- Minimal base image used
- Dependencies cached in separate layer

### Runtime Optimization
- Single worker process (suitable for demo)
- Async FastAPI for better concurrency
- Health checks for reliability
- Proper logging configuration

## Compliance

This Docker implementation meets the Vietnamese assignment requirements:

- ✅ **Requirement 3.1**: Dockerfile packages AI_API
- ✅ **Requirement 3.2**: Container exposes port 8000
- ✅ **Requirement 3.3**: AI_API accessible within 30 seconds
- ✅ **Requirement 3.4**: All dependencies included
- ✅ **Requirement 3.5**: Lightweight base image used
- ✅ **Requirement 9.5**: Non-root user privileges