# HƯỚNG DẪN TRIỂN KHAI HỆ THỐNG AI INFERENCE API

## TỔNG QUAN HỆ THỐNG

Hệ thống AI Inference API là một ứng dụng web được containerized sử dụng Docker, triển khai trên AWS EC2 để cung cấp dịch vụ suy luận AI qua RESTful API. Hệ thống được thiết kế để đáp ứng yêu cầu bài tập cloud computing với các tính năng:

- **FastAPI Framework**: API server hiệu suất cao
- **Docker Containerization**: Đóng gói ứng dụng và dependencies
- **AWS EC2 Deployment**: Triển khai trên cloud infrastructure
- **Auto-restart**: Tự động khởi động lại khi server reboot
- **Web Interface**: Giao diện web để test API
- **Security Features**: Rate limiting, input validation, non-root container

## KIẾN TRÚC HỆ THỐNG

```
Internet → AWS Security Group → EC2 Instance → Docker Container → FastAPI App
                                     ↓
                              Systemd Service (Auto-restart)
```

### Thành Phần Chính:
1. **EC2 Instance**: Amazon Linux 2, t2.micro (Free Tier)
2. **Docker Container**: Python 3.9-slim base image
3. **FastAPI Application**: API server với AI inference engine
4. **Security Group**: Firewall rules cho ports 22, 8000, 443
5. **Systemd Service**: Auto-start service khi boot

## CHUẨN BỊ TRIỂN KHAI

### Yêu Cầu Hệ Thống Local:
- **AWS CLI**: Phiên bản 2.x
- **Docker**: Phiên bản 20.x+
- **SSH Client**: OpenSSH hoặc PuTTY
- **rsync**: Để upload files
- **curl**: Để test API

### Yêu Cầu AWS:
- **AWS Account**: Với quyền truy cập EC2, VPC, Security Groups
- **EC2 Key Pair**: Để SSH access
- **Free Tier**: t2.micro instance (750 hours/month)

## BƯỚC 1: THIẾT LẬP AWS ENVIRONMENT

### 1.1 Cài Đặt AWS CLI

**Trên Linux/macOS:**
```bash
curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip"
unzip awscliv2.zip
sudo ./aws/install
```

**Trên Windows:**
Tải và cài đặt từ: https://aws.amazon.com/cli/

### 1.2 Cấu Hình AWS Credentials

```bash
aws configure
```
Nhập thông tin:
- **Access Key ID**: Từ AWS IAM
- **Secret Access Key**: Từ AWS IAM  
- **Default region**: us-east-1 (hoặc region gần nhất)
- **Default output format**: json

### 1.3 Tạo EC2 Key Pair

```bash
# Tạo key pair mới
aws ec2 create-key-pair --key-name ai-inference-api-key \
  --query 'KeyMaterial' --output text > ~/.ssh/ai-inference-api-key.pem

# Set permissions bảo mật
chmod 400 ~/.ssh/ai-inference-api-key.pem
```

## BƯỚC 2: CẤU HÌNH SECURITY GROUP

### 2.1 Chạy Script Tự Động

```bash
cd deployment/
chmod +x configure-security-group.sh
./configure-security-group.sh
```

### 2.2 Xác Nhận Cấu Hình

Script sẽ tạo Security Group với các rules:
- **Port 22**: SSH access từ anywhere (0.0.0.0/0)
- **Port 8000**: API access từ anywhere (0.0.0.0/0)  
- **Port 443**: HTTPS access (cho tương lai)

## BƯỚC 3: TRIỂN KHAI EC2 INSTANCE

### 3.1 Triển Khai Tự Động (Khuyến Nghị)

```bash
# Chỉnh sửa cấu hình trong script
nano deploy-to-ec2.sh

# Cập nhật biến KEY_NAME
KEY_NAME="ai-inference-api-key"

# Chạy deployment
chmod +x deploy-to-ec2.sh
./deploy-to-ec2.sh
```

Script sẽ:
1. Tạo EC2 instance với Amazon Linux 2
2. Cài đặt Docker và Docker Compose tự động
3. Cấu hình systemd service cho auto-restart
4. Trả về Public IP để truy cập

### 3.2 Triển Khai Thủ Công

**Tạo Instance qua AWS Console:**
1. Đăng nhập AWS Console → EC2
2. Launch Instance:
   - **AMI**: Amazon Linux 2 AMI
   - **Instance Type**: t2.micro
   - **Key Pair**: ai-inference-api-key
   - **Security Group**: ai-inference-api-sg
   - **Storage**: 8GB gp2

**Cài Đặt Docker:**
```bash
# SSH vào instance
ssh -i ~/.ssh/ai-inference-api-key.pem ec2-user@YOUR_PUBLIC_IP

# Chạy setup script
curl -O https://raw.githubusercontent.com/your-repo/deployment/ec2-setup.sh
chmod +x ec2-setup.sh
./ec2-setup.sh

# Logout và login lại
exit
ssh -i ~/.ssh/ai-inference-api-key.pem ec2-user@YOUR_PUBLIC_IP
```

## BƯỚC 4: UPLOAD VÀ KHỞI ĐỘNG APPLICATION

### 4.1 Sử Dụng Script Tự Động

```bash
# Set environment variables
export EC2_HOST="YOUR_EC2_PUBLIC_IP"
export KEY_FILE="~/.ssh/ai-inference-api-key.pem"

# Upload và start
chmod +x upload-and-start.sh
./upload-and-start.sh
```

### 4.2 Upload Thủ Công

```bash
# Upload application files
rsync -avz -e "ssh -i ~/.ssh/ai-inference-api-key.pem" \
  --exclude='.git' --exclude='__pycache__' \
  ../ai-inference-api/ ec2-user@YOUR_EC2_IP:/home/ec2-user/ai-inference-api/

# SSH vào EC2 và build
ssh -i ~/.ssh/ai-inference-api-key.pem ec2-user@YOUR_EC2_IP
cd ai-inference-api
docker-compose build
docker-compose up -d
```

## BƯỚC 5: XÁC THỰC TRIỂN KHAI

### 5.1 Kiểm Tra Container Status

```bash
# Trên EC2 instance
docker-compose ps

# Expected output:
#       Name                     Command               State           Ports         
# ai-inference-api   uvicorn app.main:app --hos ...   Up      0.0.0.0:8000->8000/tcp
```

### 5.2 Test Health Endpoint

```bash
curl http://YOUR_EC2_IP:8000/health
```

**Expected Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-01T00:00:00Z",
  "uptime": 123.45,
  "model_loaded": true
}
```

### 5.3 Test Prediction Endpoint

```bash
curl -X POST http://YOUR_EC2_IP:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"data": "test input"}'
```

**Expected Response:**
```json
{
  "prediction": "positive",
  "confidence": 0.85,
  "processing_time": 0.123,
  "model_version": "1.0",
  "timestamp": "2024-01-01T00:00:00Z"
}
```

### 5.4 Test Web Interface

Truy cập: `http://YOUR_EC2_IP:8000`

Giao diện web sẽ hiển thị:
- Form input để nhập dữ liệu
- Button submit để gọi API
- Area hiển thị kết quả prediction
- JSON viewer cho request/response

### 5.5 Test API Documentation

Truy cập: `http://YOUR_EC2_IP:8000/docs`

Swagger UI sẽ hiển thị:
- Interactive API documentation
- Endpoint descriptions
- Request/response schemas
- Try-it-out functionality

## BƯỚC 6: CẤU HÌNH AUTO-RESTART

### 6.1 Systemd Service

Service đã được tự động cấu hình trong quá trình setup:

```bash
# Kiểm tra service status
sudo systemctl status ai-inference-api.service

# Manual control
sudo systemctl start ai-inference-api.service
sudo systemctl stop ai-inference-api.service
sudo systemctl restart ai-inference-api.service

# Enable/disable auto-start
sudo systemctl enable ai-inference-api.service
sudo systemctl disable ai-inference-api.service
```

### 6.2 Docker Restart Policy

Container được cấu hình với restart policy:
```yaml
restart: unless-stopped
```

Điều này đảm bảo:
- Container tự động restart khi crash
- Container tự động start khi Docker daemon restart
- Container không restart khi manually stopped

### 6.3 Test Auto-Restart

```bash
# Test container restart
docker-compose restart ai-inference-api

# Test system reboot
sudo reboot

# Sau khi reboot, kiểm tra service
sudo systemctl status ai-inference-api.service
docker-compose ps
```

## MONITORING VÀ LOGS

### 7.1 Container Logs

```bash
# Real-time logs
docker-compose logs -f ai-inference-api

# Recent logs
docker-compose logs --tail 100 ai-inference-api

# Logs với timestamp
docker-compose logs -t ai-inference-api
```

### 7.2 System Logs

```bash
# Systemd service logs
sudo journalctl -u ai-inference-api.service -f

# Docker daemon logs
sudo journalctl -u docker.service -f

# System messages
sudo tail -f /var/log/messages
```

### 7.3 Application Logs

```bash
# Application logs (nếu có file logging)
tail -f /home/ec2-user/ai-inference-api/logs/api.log

# Container internal logs
docker exec -it ai-inference-api tail -f /app/logs/api.log
```

### 7.4 Resource Monitoring

```bash
# Container resource usage
docker stats

# System resource usage
htop
free -m
df -h
iostat 1
```

## BẢO MẬT VÀ TỐI ƯU HÓA

### 8.1 Security Best Practices

**Đã Implement:**
- Non-root container user
- Input validation và sanitization
- Rate limiting để prevent abuse
- Error message sanitization
- Security Group firewall rules

**Khuyến Nghị Thêm:**
```bash
# Restrict SSH access to your IP only
aws ec2 authorize-security-group-ingress \
  --group-id sg-xxxxxxxxx \
  --protocol tcp --port 22 \
  --cidr YOUR_IP/32

# Enable CloudWatch monitoring
aws ec2 monitor-instances --instance-ids i-xxxxxxxxx

# Setup SSL certificate (Let's Encrypt)
sudo yum install -y certbot
sudo certbot certonly --standalone -d your-domain.com
```

### 8.2 Performance Optimization

```bash
# Optimize Docker images
docker system prune -a

# Monitor performance
docker stats --no-stream
top
iotop

# Scale resources if needed
# Upgrade to larger instance type
# Add Application Load Balancer
# Use Auto Scaling Groups
```

### 8.3 Cost Optimization

```bash
# Monitor costs
aws ce get-cost-and-usage \
  --time-period Start=2024-01-01,End=2024-01-31 \
  --granularity MONTHLY \
  --metrics BlendedCost

# Stop instance when not needed
aws ec2 stop-instances --instance-ids i-xxxxxxxxx

# Use Spot Instances for development
# Setup billing alerts
```

## XỬ LÝ SỰ CỐ

### 9.1 Common Issues

**Container không start:**
```bash
# Check logs
docker-compose logs ai-inference-api

# Rebuild image
docker-compose build --no-cache
docker-compose up -d
```

**API không accessible:**
```bash
# Check Security Group
aws ec2 describe-security-groups --group-names ai-inference-api-sg

# Check port binding
netstat -tlnp | grep 8000

# Test local connection
curl http://localhost:8000/health
```

**High resource usage:**
```bash
# Check resource limits
docker stats

# Optimize application
# Add resource limits in docker-compose.yml
deploy:
  resources:
    limits:
      memory: 512M
      cpus: '0.5'
```

### 9.2 Recovery Procedures

**Complete system recovery:**
```bash
# Stop services
sudo systemctl stop ai-inference-api.service
docker-compose down

# Clean up
docker system prune -a

# Re-deploy
cd deployment/
./deploy-to-ec2.sh
./upload-and-start.sh
```

**Backup và restore:**
```bash
# Backup
tar -czf backup-$(date +%Y%m%d).tar.gz /home/ec2-user/ai-inference-api/

# Restore
tar -xzf backup-20240101.tar.gz -C /
```

## KẾT LUẬN

Sau khi hoàn thành các bước trên, bạn sẽ có:

✅ **EC2 Instance** chạy Amazon Linux 2 với Docker  
✅ **AI Inference API** accessible tại `http://PUBLIC_IP:8000`  
✅ **Web Interface** để test API  
✅ **Auto-restart** khi server reboot  
✅ **Security Group** cấu hình đúng  
✅ **Monitoring** và logging setup  
✅ **Documentation** và troubleshooting guides  

### URLs Quan Trọng:
- **API Health**: `http://YOUR_EC2_IP:8000/health`
- **API Prediction**: `http://YOUR_EC2_IP:8000/predict`
- **Web Interface**: `http://YOUR_EC2_IP:8000`
- **API Docs**: `http://YOUR_EC2_IP:8000/docs`

### Test Commands:
```bash
# Health check
curl http://YOUR_EC2_IP:8000/health

# Prediction test
curl -X POST http://YOUR_EC2_IP:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"data": "test input"}'

# Load test với ab
ab -n 100 -c 10 http://YOUR_EC2_IP:8000/health
```

Hệ thống đã sẵn sàng cho demonstration và đáp ứng tất cả yêu cầu của bài tập cloud computing!