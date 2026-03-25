# Hướng Dẫn Xử Lý Sự Cố - AI Inference API Deployment

## Mục Lục

1. [Sự Cố Deployment](#sự-cố-deployment)
2. [Sự Cố Container](#sự-cố-container)
3. [Sự Cố Network](#sự-cố-network)
4. [Sự Cố Performance](#sự-cố-performance)
5. [Sự Cố Security](#sự-cố-security)
6. [Sự Cố AWS](#sự-cố-aws)

## Sự Cố Deployment

### 1. AWS CLI Không Được Cấu Hình

**Triệu chứng:**
```
Error: AWS credentials not configured
```

**Giải pháp:**
```bash
# Cấu hình AWS credentials
aws configure

# Hoặc set environment variables
export AWS_ACCESS_KEY_ID=your_access_key
export AWS_SECRET_ACCESS_KEY=your_secret_key
export AWS_DEFAULT_REGION=us-east-1
```

**Kiểm tra:**
```bash
aws sts get-caller-identity
```

### 2. Security Group Không Tồn Tại

**Triệu chứng:**
```
Error: Security group 'ai-inference-api-sg' not found
```

**Giải pháp:**
```bash
# Chạy script tạo security group
./configure-security-group.sh

# Hoặc tạo thủ công
aws ec2 create-security-group --group-name ai-inference-api-sg --description "AI API Security Group"
```

### 3. Key Pair Không Tồn Tại

**Triệu chứng:**
```
Error: The key pair 'your-key' does not exist
```

**Giải pháp:**
```bash
# Tạo key pair mới
aws ec2 create-key-pair --key-name ai-inference-api-key --query 'KeyMaterial' --output text > ~/.ssh/ai-inference-api-key.pem
chmod 400 ~/.ssh/ai-inference-api-key.pem

# Hoặc upload existing key
aws ec2 import-key-pair --key-name ai-inference-api-key --public-key-material fileb://~/.ssh/id_rsa.pub
```

### 4. Instance Launch Thất Bại

**Triệu chứng:**
```
Error: InsufficientInstanceCapacity
```

**Giải pháp:**
```bash
# Thử region khác
aws configure set region us-west-2

# Hoặc thử instance type khác
# Sửa INSTANCE_TYPE trong deploy-to-ec2.sh
INSTANCE_TYPE="t3.micro"
```

## Sự Cố Container

### 1. Docker Không Start

**Triệu chứng:**
```
Cannot connect to the Docker daemon
```

**Giải pháp:**
```bash
# Start Docker service
sudo systemctl start docker
sudo systemctl enable docker

# Add user to docker group
sudo usermod -a -G docker ec2-user

# Logout và login lại
exit
ssh -i ~/.ssh/your-key.pem ec2-user@your-ip
```

### 2. Container Build Thất Bại

**Triệu chứng:**
```
ERROR: failed to solve: process "/bin/sh -c pip install -r requirements.txt" did not complete successfully
```

**Giải pháp:**
```bash
# Kiểm tra requirements.txt
cat requirements.txt

# Build với verbose output
docker-compose build --no-cache --progress=plain

# Kiểm tra disk space
df -h

# Clean up Docker
docker system prune -a
```

### 3. Container Không Start

**Triệu chứng:**
```
Container exits immediately with code 1
```

**Giải pháp:**
```bash
# Xem logs chi tiết
docker-compose logs ai-inference-api

# Run container interactively để debug
docker run -it --rm ai-inference-api:latest /bin/bash

# Kiểm tra health check
docker-compose ps
```

### 4. Health Check Thất Bại

**Triệu chứng:**
```
Health check failed: Connection refused
```

**Giải pháp:**
```bash
# Kiểm tra port binding
docker-compose ps
netstat -tlnp | grep 8000

# Test từ bên trong container
docker exec -it ai-inference-api curl http://localhost:8000/health

# Kiểm tra application logs
docker-compose logs -f ai-inference-api
```

## Sự Cố Network

### 1. Không Thể Truy Cập API

**Triệu chứng:**
```
curl: (7) Failed to connect to IP:8000: Connection refused
```

**Giải pháp:**
```bash
# Kiểm tra Security Group
aws ec2 describe-security-groups --group-names ai-inference-api-sg

# Kiểm tra port trên EC2
ssh -i ~/.ssh/your-key.pem ec2-user@your-ip
netstat -tlnp | grep 8000

# Kiểm tra container status
docker-compose ps

# Test local connection trên EC2
curl http://localhost:8000/health
```

### 2. SSH Connection Thất Bại

**Triệu chứng:**
```
Permission denied (publickey)
```

**Giải pháp:**
```bash
# Kiểm tra key permissions
ls -la ~/.ssh/your-key.pem
chmod 400 ~/.ssh/your-key.pem

# Sử dụng verbose SSH
ssh -v -i ~/.ssh/your-key.pem ec2-user@your-ip

# Kiểm tra Security Group có allow port 22
aws ec2 describe-security-groups --group-names ai-inference-api-sg
```

### 3. Timeout Issues

**Triệu chứng:**
```
curl: (28) Operation timed out after 30000 milliseconds
```

**Giải pháp:**
```bash
# Kiểm tra instance status
aws ec2 describe-instances --instance-ids i-1234567890abcdef0

# Kiểm tra system load trên EC2
ssh -i ~/.ssh/your-key.pem ec2-user@your-ip
top
free -m
df -h

# Restart container
docker-compose restart ai-inference-api
```

## Sự Cố Performance

### 1. Response Time Chậm

**Triệu chứng:**
API response > 1 giây

**Giải pháp:**
```bash
# Kiểm tra resource usage
docker stats

# Kiểm tra system metrics
htop
iostat 1

# Optimize container resources
# Sửa docker-compose.yml:
deploy:
  resources:
    limits:
      memory: 1G
      cpus: '0.5'
```

### 2. High Memory Usage

**Triệu chứng:**
```
Container killed due to OOM
```

**Giải pháp:**
```bash
# Kiểm tra memory usage
free -m
docker stats

# Increase instance size
# Hoặc optimize application code
# Thêm memory limit trong docker-compose.yml
mem_limit: 512m
```

### 3. High CPU Usage

**Triệu chứng:**
CPU usage > 80%

**Giải pháp:**
```bash
# Kiểm tra processes
top
ps aux | grep python

# Profile application
# Thêm monitoring endpoints
# Optimize inference engine
```

## Sự Cố Security

### 1. Unauthorized Access

**Triệu chứng:**
```
403 Forbidden hoặc 401 Unauthorized
```

**Giải pháp:**
```bash
# Kiểm tra rate limiting
curl -v http://your-ip:8000/predict

# Kiểm tra logs
docker-compose logs ai-inference-api | grep -i error

# Adjust rate limiting settings
# Sửa trong application code
```

### 2. SSL/TLS Issues

**Triệu chứng:**
```
SSL certificate verify failed
```

**Giải pháp:**
```bash
# Disable SSL verification cho testing
curl -k https://your-ip:8000/health

# Setup proper SSL certificate
# Sử dụng Let's Encrypt hoặc AWS Certificate Manager
```

## Sự Cố AWS

### 1. Instance Terminated Unexpectedly

**Triệu chứng:**
Instance state: terminated

**Giải pháp:**
```bash
# Kiểm tra instance events
aws ec2 describe-instances --instance-ids i-1234567890abcdef0

# Kiểm tra CloudWatch logs
aws logs describe-log-groups

# Enable detailed monitoring
aws ec2 monitor-instances --instance-ids i-1234567890abcdef0
```

### 2. Billing Issues

**Triệu chứng:**
Unexpected charges

**Giải pháp:**
```bash
# Kiểm tra cost
aws ce get-cost-and-usage --time-period Start=2024-01-01,End=2024-01-31 --granularity MONTHLY --metrics BlendedCost

# Stop unused instances
aws ec2 stop-instances --instance-ids i-1234567890abcdef0

# Set up billing alerts
aws budgets create-budget --account-id 123456789012 --budget file://budget.json
```

### 3. Region/AZ Issues

**Triệu chứng:**
```
Error: Unsupported operation
```

**Giải pháp:**
```bash
# Kiểm tra available regions
aws ec2 describe-regions

# Switch region
aws configure set region us-west-2

# Kiểm tra service availability
aws ec2 describe-availability-zones
```

## Debug Commands Hữu Ích

### System Information

```bash
# EC2 instance metadata
curl http://169.254.169.254/latest/meta-data/instance-id
curl http://169.254.169.254/latest/meta-data/public-ipv4
curl http://169.254.169.254/latest/meta-data/instance-type

# System resources
free -m
df -h
lscpu
uname -a
```

### Docker Debugging

```bash
# Container inspection
docker inspect ai-inference-api
docker logs --tail 50 ai-inference-api
docker exec -it ai-inference-api /bin/bash

# Network debugging
docker network ls
docker port ai-inference-api

# Image debugging
docker images
docker history ai-inference-api:latest
```

### Application Debugging

```bash
# Test endpoints
curl -X GET http://localhost:8000/health
curl -X POST http://localhost:8000/predict -H "Content-Type: application/json" -d '{"data": "test"}'
curl -X GET http://localhost:8000/docs

# Check processes
ps aux | grep uvicorn
netstat -tlnp | grep 8000
lsof -i :8000
```

## Emergency Recovery

### Complete System Recovery

```bash
# 1. Stop all services
sudo systemctl stop ai-inference-api.service
docker-compose down

# 2. Clean up Docker
docker system prune -a
docker volume prune

# 3. Re-deploy from scratch
cd deployment/
./deploy-to-ec2.sh

# 4. Upload fresh code
./upload-and-start.sh
```

### Data Recovery

```bash
# Backup before recovery
tar -czf backup-$(date +%Y%m%d).tar.gz /home/ec2-user/ai-inference-api/

# Restore from backup
tar -xzf backup-20240101.tar.gz -C /
```

## Liên Hệ Support

Nếu vẫn gặp sự cố sau khi thử các giải pháp trên:

1. Thu thập logs: `docker-compose logs > debug.log`
2. Thu thập system info: `uname -a; free -m; df -h > system.log`
3. Tạo GitHub issue với logs đính kèm
4. Liên hệ qua email với thông tin chi tiết

---

**Lưu ý**: Luôn backup dữ liệu trước khi thực hiện các thao tác recovery.