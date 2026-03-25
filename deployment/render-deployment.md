# Hướng Dẫn Deploy AI Inference API lên Render

## Tổng Quan

Render là một platform cloud hiện đại cho phép deploy ứng dụng web một cách dễ dàng với Docker. Hướng dẫn này sẽ giúp bạn deploy AI Inference API lên Render.

## Yêu Cầu Trước Khi Deploy

1. **Tài khoản Render**: Đăng ký tại [render.com](https://render.com)
2. **GitHub Repository**: Code cần được push lên GitHub
3. **Docker**: Đảm bảo Dockerfile hoạt động tốt

## Các Bước Deploy

### Bước 1: Chuẩn Bị Repository

```bash
# Đảm bảo tất cả files đã được commit
git add .
git commit -m "Ready for Render deployment"
git push origin main
```

### Bước 2: Tạo Web Service trên Render

1. Đăng nhập vào [Render Dashboard](https://dashboard.render.com)
2. Click **"New +"** → **"Web Service"**
3. Connect GitHub repository chứa code
4. Chọn repository: `your-username/ai-inference-api`
5. Chọn branch: `main`

### Bước 3: Cấu Hình Service

**Basic Settings:**
- **Name**: `ai-inference-api`
- **Region**: `Oregon (US West)`
- **Branch**: `main`
- **Runtime**: `Docker`

**Build Settings:**
- **Dockerfile Path**: `./Dockerfile`
- **Docker Context**: `.` (root directory)

**Deploy Settings:**
- **Auto-Deploy**: `Yes` (tự động deploy khi có commit mới)

### Bước 4: Environment Variables

Thêm các environment variables sau:

```
PYTHONPATH=/app
LOG_LEVEL=INFO
ENVIRONMENT=production
PORT=8000
```

### Bước 5: Health Check

- **Health Check Path**: `/health`
- **Health Check Grace Period**: `30 seconds`

### Bước 6: Deploy

1. Click **"Create Web Service"**
2. Render sẽ tự động:
   - Clone repository
   - Build Docker image
   - Deploy container
   - Assign public URL

## Sau Khi Deploy

### Kiểm Tra Service

1. **Service URL**: Render sẽ cung cấp URL dạng `https://ai-inference-api-xxxx.onrender.com`

2. **Test Endpoints**:
   ```bash
   # Health check
   curl https://your-app-url.onrender.com/health
   
   # API prediction
   curl -X POST https://your-app-url.onrender.com/predict \
     -H "Content-Type: application/json" \
     -d '{"data": "test message"}'
   
   # Web interface
   curl https://your-app-url.onrender.com/
   ```

3. **API Documentation**: `https://your-app-url.onrender.com/docs`

### Monitoring

1. **Render Dashboard**: Xem logs, metrics, và deployment history
2. **Application Logs**: Truy cập qua Render dashboard
3. **Health Monitoring**: Render tự động monitor `/health` endpoint

## Troubleshooting

### Lỗi Thường Gặp

**1. Build Failed**
```
Error: Docker build failed
```
**Giải pháp**: Kiểm tra Dockerfile và dependencies trong requirements.txt

**2. Health Check Failed**
```
Error: Health check timeout
```
**Giải pháp**: Đảm bảo `/health` endpoint phản hồi trong 30 giây

**3. Port Binding Error**
```
Error: Port already in use
```
**Giải pháp**: Đảm bảo app bind với `0.0.0.0:$PORT`

### Debug Commands

```bash
# Xem logs realtime
render logs --service ai-inference-api --follow

# Restart service
render services restart ai-inference-api

# Check service status
render services list
```

## Tối Ưu Hóa

### Performance

1. **Free Tier Limitations**:
   - Service sleep sau 15 phút không hoạt động
   - 750 giờ/tháng miễn phí
   - 512MB RAM

2. **Keep-Alive**: Sử dụng external monitoring để keep service active

### Security

1. **HTTPS**: Render tự động cung cấp SSL certificate
2. **Environment Variables**: Lưu trữ secrets an toàn
3. **Rate Limiting**: Đã implement trong application

## Scaling

### Upgrade Plans

- **Starter**: $7/month - Always on, custom domains
- **Standard**: $25/month - More resources, faster builds
- **Pro**: $85/month - High performance, priority support

### Horizontal Scaling

```yaml
# render.yaml
services:
  - type: web
    name: ai-inference-api
    numInstances: 2  # Multiple instances
    plan: starter    # Paid plan required
```

## Backup và Recovery

### Database Backup (nếu có)
```bash
# Backup logs
render logs --service ai-inference-api > backup.log
```

### Code Backup
- Repository đã được backup trên GitHub
- Render giữ deployment history

## Support

- **Render Documentation**: [docs.render.com](https://docs.render.com)
- **Community**: [community.render.com](https://community.render.com)
- **Support**: support@render.com

## Kết Luận

Deploy trên Render rất đơn giản với Docker. Service sẽ có URL public và tự động scale theo traffic. Phù hợp cho demo và production nhỏ.