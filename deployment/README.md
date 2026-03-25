# Hướng Dẫn Triển Khai AI Inference API trên AWS EC2

## Tổng Quan

Tài liệu này cung cấp hướng dẫn chi tiết để triển khai AI Inference API lên AWS EC2 instance. Hệ thống sử dụng Docker containerization và được cấu hình để tự động khởi động lại khi server reboot.

## Yêu Cầu Hệ Thống

### AWS Requirements
- Tài khoản AWS với quyền truy cập EC2
- AWS CLI được cài đặt và cấu hình
- EC2 Key Pair để SSH access
- VPC và Security Group permissions

### Local Requirements
- Docker và Docker Compose
- SSH client
- rsync (cho file upload)
- curl (cho testing)

## Cấu Trúc Thư Mục Deployment

```
deployment/
├── README.md                    # Tài liệu này
├── ec2-setup.sh                # Script cài đặt Docker trên EC2
├── configure-security-group.sh # Script cấu hình Security Group
├── deploy-to-ec2.sh            # Script tự động tạo EC2 instance
├── upload-and-start.sh         # Script upload code và khởi động
└── troubleshooting.md          # Hướng dẫn xử lý sự cố
```

## Hướng Dẫn Triển Khai Từng Bước

### Bước 1: Chuẩn Bị AWS Environment

#### 1.1 Cài Đặt và Cấu Hình AWS CLI

```bash
# Cài đặt AWS CLI (nếu chưa có)
curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip"
unzip awscliv2.zip
sudo ./aws/install

# Cấu hình credentials
aws configure
# Nhập: Access Key ID, Secret Access Key, Region (vd: us-east-1), Output format (json)
```

#### 1.2 Tạo EC2 Key Pair

```bash
# Tạo key pair mới
aws ec2 create-key-pair --key-name ai-inference-api-key --query 'KeyMaterial' --output text > ~/.ssh/ai-inference-api-key.pem

# Set permissions
chmod 400 ~/.ssh/ai-inference-api-key.pem
```

### Bước 2: Cấu Hình Security Group

```bash
cd deployment/
chmod +x configure-security-group.sh
./configure-security-group.sh
```

Script này sẽ:
- Tạo Security Group với tên "ai-inference-api-sg"
- Mở port 22 (SSH), 8000 (API), và 443 (HTTPS)
- Cấu hình inbound rules cho public access

### Bước 3: Triển Khai Tự Động (Khuyến Nghị)

#### 3.1 Sử Dụng Script Tự Động

```bash
# Chỉnh sửa biến cấu hình trong deploy-to-ec2.sh
nano deploy-to-ec2.sh
# Cập nhật: KEY_NAME="ai-inference-api-key"

# Chạy deployment
chmod +x deploy-to-ec2.sh
./deploy-to-ec2.sh
```

#### 3.2 Upload và Khởi Động Application

```bash
# Cập nhật thông tin EC2 trong upload-and-start.sh
export EC2_HOST="YOUR_EC2_PUBLIC_IP"
export KEY_FILE="~/.ssh/ai-inference-api-key.pem"

# Upload và start
chmod +x upload-and-start.sh
./upload-and-start.sh
```

### Bước 4: Triển Khai Thủ Công (Tùy Chọn)

#### 4.1 Tạo EC2 Instance Thủ Công

1. Đăng nhập AWS Console
2. Vào EC2 Dashboard
3. Launch Instance:
   - AMI: Amazon Linux 2
   - Instance Type: t2.micro (Free Tier)
   - Key Pair: ai-inference-api-key
   - Security Group: ai-inference-api-sg
   - Storage: 8GB gp2

#### 4.2 Cài Đặt Docker Trên EC2

```bash
# SSH vào EC2
ssh -i ~/.ssh/ai-inference-api-key.pem ec2-user@YOUR_EC2_IP

# Chạy setup script
curl -O https://raw.githubusercontent.com/your-repo/deployment/ec2-setup.sh
chmod +x ec2-setup.sh
./ec2-setup.sh

# Logout và login lại để group changes có hiệu lực
exit
ssh -i ~/.ssh/ai-inference-api-key.pem ec2-user@YOUR_EC2_IP
```

#### 4.3 Upload Application Code

```bash
# Từ local machine
rsync -avz -e "ssh -i ~/.ssh/ai-inference-api-key.pem" \
    ../ai-inference-api/ ec2-user@YOUR_EC2_IP:/home/ec2-user/ai-inference-api/
```

#### 4.4 Build và Start Application

```bash
# Trên EC2 instance
cd /home/ec2-user/ai-inference-api
docker-compose build
docker-compose up -d

# Kiểm tra status
docker-compose ps
docker-compose logs -f
```

## Cấu Hình Tự Động Khởi Động

### Systemd Service Configuration

Service đã được tự động cấu hình trong quá trình setup:

```bash
# Kiểm tra service status
sudo systemctl status ai-inference-api.service

# Start/Stop service
sudo systemctl start ai-inference-api.service
sudo systemctl stop ai-inference-api.service

# Enable/Disable auto-start
sudo systemctl enable ai-inference-api.service
sudo systemctl disable ai-inference-api.service
```

### Docker Restart Policy

Container được cấu hình với `restart: unless-stopped` policy:
- Tự động restart khi container crash
- Tự động start khi Docker daemon restart
- Không restart khi manually stopped

## Kiểm Tra và Xác Thực

### Health Check

```bash
# Kiểm tra health endpoint
curl http://YOUR_EC2_IP:8000/health

# Expected response:
{
  "status": "healthy",
  "timestamp": "2024-01-01T00:00:00Z",
  "uptime": 123.45,
  "model_loaded": true
}
```

### API Testing

```bash
# Test prediction endpoint
curl -X POST http://YOUR_EC2_IP:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"data": "test input"}'

# Expected response:
{
  "prediction": "positive",
  "confidence": 0.85,
  "processing_time": 0.123,
  "model_version": "1.0",
  "timestamp": "2024-01-01T00:00:00Z"
}
```

### Web Interface

Truy cập web interface tại: `http://YOUR_EC2_IP:8000`

### API Documentation

Xem API documentation tại: `http://YOUR_EC2_IP:8000/docs`

## Monitoring và Logs

### Container Logs

```bash
# Xem logs real-time
docker-compose logs -f

# Xem logs của service cụ thể
docker-compose logs ai-inference-api

# Xem logs với timestamp
docker-compose logs -t ai-inference-api
```

### System Logs

```bash
# Systemd service logs
sudo journalctl -u ai-inference-api.service -f

# Docker daemon logs
sudo journalctl -u docker.service -f
```

### Application Logs

```bash
# Application logs (nếu có volume mount)
tail -f /home/ec2-user/ai-inference-api/logs/api.log
```

## Security Considerations

### Firewall Configuration

Security Group đã được cấu hình với:
- Port 22: SSH access (restrict to your IP for better security)
- Port 8000: API access (public)
- Port 443: HTTPS (for future SSL setup)

### SSL/HTTPS Setup (Tùy Chọn)

Để enable HTTPS:

1. Obtain SSL certificate (Let's Encrypt recommended)
2. Configure nginx reverse proxy
3. Update Security Group to allow port 443
4. Redirect HTTP to HTTPS

### Access Control

- Container chạy với non-root user
- Input validation được implement trong API
- Rate limiting để prevent abuse
- Error messages được sanitized

## Backup và Recovery

### Database Backup (Nếu Có)

```bash
# Backup container volumes
docker run --rm -v ai-inference-api_logs:/data -v $(pwd):/backup alpine tar czf /backup/logs-backup.tar.gz /data
```

### Application Backup

```bash
# Backup entire application directory
tar -czf ai-inference-api-backup-$(date +%Y%m%d).tar.gz /home/ec2-user/ai-inference-api/
```

### Recovery Process

1. Launch new EC2 instance
2. Run setup scripts
3. Restore application files
4. Start services

## Performance Tuning

### Resource Monitoring

```bash
# Container resource usage
docker stats

# System resource usage
htop
df -h
free -m
```

### Scaling Options

- **Vertical Scaling**: Upgrade to larger instance type
- **Horizontal Scaling**: Use Application Load Balancer + Auto Scaling Group
- **Container Scaling**: Increase Docker Compose replicas

## Cost Optimization

### Free Tier Usage

- t2.micro instance: 750 hours/month free
- 30GB EBS storage free
- Monitor usage in AWS Billing Dashboard

### Cost Monitoring

```bash
# Check instance costs
aws ce get-cost-and-usage --time-period Start=2024-01-01,End=2024-01-31 --granularity MONTHLY --metrics BlendedCost
```

## Troubleshooting

Xem file `troubleshooting.md` để biết chi tiết về:
- Common deployment issues
- Container startup problems
- Network connectivity issues
- Performance problems
- Security issues

## Support và Liên Hệ

- GitHub Issues: [Repository URL]
- Documentation: [Documentation URL]
- Email: [Support Email]

---

**Lưu Ý**: Tài liệu này được viết cho mục đích học tập. Trong môi trường production, cần thêm các biện pháp security và monitoring nâng cao.