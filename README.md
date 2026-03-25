# AI Inference API - Hệ Thống Deploy AI trên Cloud

## 🎯 Tổng Quan

AI Inference API là một hệ thống suy luận AI hoàn chỉnh được thiết kế cho bài tập cloud computing. Hệ thống cung cấp RESTful API để thực hiện predictions, web interface để testing, và được containerized với Docker để deploy dễ dàng lên cloud platforms.

## ✨ Tính Năng

- **🤖 AI Inference Engine**: Rule-based model với sentiment analysis
- **🌐 RESTful API**: FastAPI với automatic documentation
- **💻 Web Interface**: Giao diện thân thiện để test API
- **🐳 Docker Support**: Containerized application
- **☁️ Cloud Ready**: Deploy lên AWS EC2, Render, hoặc các platforms khác
- **📊 Monitoring**: Health checks, logging, và metrics
- **🔒 Security**: Rate limiting, input validation, error sanitization
- **⚡ Performance**: Async processing, caching, circuit breaker

## 🏗️ Kiến Trúc Hệ Thống

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Client/Web    │───▶│   FastAPI App   │───▶│ Inference Engine│
│   Interface     │    │   (Port 8000)   │    │   (AI Model)    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │
                                ▼
                       ┌─────────────────┐
                       │   Docker        │
                       │   Container     │
                       └─────────────────┘
                                │
                                ▼
                       ┌─────────────────┐
                       │   Cloud         │
                       │   Platform      │
                       └─────────────────┘
```

## 🚀 Quick Start

### Yêu Cầu Hệ Thống

- Python 3.9+
- Docker (optional)
- Git

### Cài Đặt Local

```bash
# Clone repository
git clone <your-repo-url>
cd ai-inference-api

# Cài đặt dependencies
pip install -r requirements.txt

# Chạy application
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Sử Dụng Docker

```bash
# Build image
docker build -t ai-inference-api .

# Run container
docker run -p 8000:8000 ai-inference-api

# Hoặc sử dụng docker-compose
docker-compose up
```

## 📡 API Endpoints

### Core Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Web interface |
| POST | `/predict` | AI prediction |
| GET | `/health` | Health check |
| GET | `/docs` | API documentation |

### API Examples

**Health Check:**
```bash
curl http://localhost:8000/health
```

**Prediction:**
```bash
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"data": "I love this product!"}'
```

**Response:**
```json
{
  "prediction": "positive",
  "confidence": 0.85,
  "processing_time": 0.123,
  "model_version": "1.0",
  "timestamp": "2024-01-01T00:00:00Z"
}
```

## 🌐 Web Interface

Truy cập `http://localhost:8000` để sử dụng web interface:

- **Input Form**: Nhập text để prediction
- **Result Display**: Hiển thị kết quả và JSON response
- **API Links**: Truy cập nhanh đến health check và documentation

## ☁️ Cloud Deployment

### Deploy lên Render (Recommended)

1. **Chuẩn bị:**
   ```bash
   # Chạy script deployment
   ./deployment/deploy-to-render.sh
   ```

2. **Render Setup:**
   - Đăng nhập [Render Dashboard](https://dashboard.render.com)
   - New + → Web Service
   - Connect GitHub repository
   - Render tự động detect `render.yaml`

3. **Configuration:**
   - Runtime: Docker
   - Health Check: `/health`
   - Environment: Production

### Deploy lên AWS EC2

```bash
# Sử dụng deployment scripts
./deployment/deploy-to-ec2.sh
```

Chi tiết xem: [AWS Deployment Guide](deployment/README.md)

## 🧪 Testing

### Unit Tests
```bash
# Chạy tất cả tests
python -m pytest tests/ -v

# Test specific module
python -m pytest tests/test_api.py -v
```

### Property-Based Tests
```bash
# Chạy property tests
python -m pytest tests/test_properties.py -v
```

### Performance Tests
```bash
# Load testing với Locust
python -m pytest tests/test_performance.py -v
```

## 📊 Monitoring và Logging

### Health Monitoring
- **Endpoint**: `/health`
- **Metrics**: Uptime, model status, system health

### Logging
- **Format**: Structured JSON logging
- **Levels**: DEBUG, INFO, WARNING, ERROR
- **Output**: Console và file logs

### Performance Metrics
- **Response Time**: < 1 second
- **Throughput**: 100+ requests/second
- **Availability**: 99%+ uptime

## 🔒 Security Features

- **Input Validation**: Pydantic models
- **Rate Limiting**: Per-IP request limits
- **Error Sanitization**: No information disclosure
- **HTTPS**: SSL/TLS encryption (cloud deployment)
- **Non-root Container**: Security best practices

## 🛠️ Development

### Project Structure
```
ai-inference-api/
├── app/
│   ├── main.py              # FastAPI application
│   ├── api/
│   │   └── endpoints.py     # API routes
│   ├── models/
│   │   └── inference.py     # AI model
│   └── static/
│       └── index.html       # Web interface
├── tests/                   # Test suite
├── deployment/              # Deployment scripts
├── Dockerfile              # Container configuration
├── render.yaml             # Render deployment config
└── requirements.txt        # Python dependencies
```

### Adding New Features

1. **API Endpoints**: Thêm vào `app/api/endpoints.py`
2. **Models**: Implement trong `app/models/`
3. **Tests**: Tạo tests trong `tests/`
4. **Documentation**: Cập nhật README và API docs

## 📈 Performance Optimization

### Caching
- **Response Caching**: Cache frequent predictions
- **Model Caching**: In-memory model storage

### Async Processing
- **FastAPI Async**: Non-blocking request handling
- **Background Tasks**: Async logging và monitoring

### Resource Management
- **Memory**: 512MB limit
- **CPU**: Optimized for single-core
- **Disk**: Minimal storage usage

## 🐛 Troubleshooting

### Common Issues

**Port Already in Use:**
```bash
# Kill process on port 8000
lsof -ti:8000 | xargs kill -9
```

**Docker Build Failed:**
```bash
# Clean Docker cache
docker system prune -a
```

**Health Check Failed:**
```bash
# Check application logs
docker logs <container-id>
```

### Debug Mode
```bash
# Run with debug logging
LOG_LEVEL=DEBUG python -m uvicorn app.main:app --reload
```

## 📚 Documentation

- **API Docs**: `/docs` (Swagger UI)
- **Health Check**: `/health`
- **Deployment**: [deployment/README.md](deployment/README.md)
- **Architecture**: [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md)

## 🤝 Contributing

1. Fork repository
2. Create feature branch
3. Add tests for new features
4. Ensure all tests pass
5. Submit pull request

## 📄 License

MIT License - xem [LICENSE](LICENSE) file.

## 👥 Support

- **Issues**: GitHub Issues
- **Documentation**: README và deployment guides
- **Email**: support@example.com

## 🎉 Demo

**Live Demo**: [https://ai-inference-api-demo.onrender.com](https://ai-inference-api-demo.onrender.com)

**Test Commands:**
```bash
# Health check
curl https://ai-inference-api-demo.onrender.com/health

# Prediction
curl -X POST https://ai-inference-api-demo.onrender.com/predict \
  -H "Content-Type: application/json" \
  -d '{"data": "This is amazing!"}'
```

---

**Được phát triển cho bài tập Cloud Computing - Trường Đại học Việt Nam** 🇻🇳