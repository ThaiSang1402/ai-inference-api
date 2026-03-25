# DEPLOYMENT CHECKLIST - AI Inference API

## Pre-Deployment Checklist

### ✅ AWS Environment Setup
- [ ] AWS CLI installed and configured
- [ ] AWS credentials configured (`aws configure`)
- [ ] EC2 key pair created and saved securely
- [ ] Default VPC available in target region
- [ ] IAM permissions for EC2, VPC, Security Groups

### ✅ Local Environment Setup  
- [ ] Docker installed and running
- [ ] SSH client available
- [ ] rsync installed (for file upload)
- [ ] curl installed (for testing)
- [ ] Project files ready for deployment

### ✅ Security Configuration
- [ ] Security group created with proper rules
- [ ] Key pair permissions set correctly (chmod 400)
- [ ] Firewall rules reviewed and approved
- [ ] Access restrictions planned (if needed)

## Deployment Process Checklist

### ✅ Phase 1: Infrastructure Setup
- [ ] Run `configure-security-group.sh`
- [ ] Verify security group creation
- [ ] Update deployment scripts with correct key name
- [ ] Run `deploy-to-ec2.sh` or create instance manually
- [ ] Verify EC2 instance is running
- [ ] Note down public IP address

### ✅ Phase 2: Application Deployment
- [ ] Update `upload-and-start.sh` with EC2 IP and key path
- [ ] Run `upload-and-start.sh` or upload manually
- [ ] Verify Docker installation on EC2
- [ ] Verify application files uploaded
- [ ] Build Docker image successfully
- [ ] Start containers with docker-compose
- [ ] Verify containers are running

### ✅ Phase 3: Service Configuration
- [ ] Systemd service created and enabled
- [ ] Auto-restart functionality tested
- [ ] Container restart policy configured
- [ ] Log rotation configured (if needed)
- [ ] Monitoring setup (basic)

## Post-Deployment Validation

### ✅ Functional Testing
- [ ] Health endpoint responds: `GET /health`
- [ ] Prediction endpoint works: `POST /predict`
- [ ] Web interface accessible: `GET /`
- [ ] API documentation available: `GET /docs`
- [ ] Error handling works with invalid input
- [ ] Response times under 1 second

### ✅ Performance Testing
- [ ] Single request performance acceptable
- [ ] Concurrent requests handled properly
- [ ] Memory usage within limits
- [ ] CPU usage reasonable under load
- [ ] Container resource limits working

### ✅ Security Testing
- [ ] Input validation working
- [ ] Rate limiting functional (if implemented)
- [ ] Error messages sanitized
- [ ] Container running as non-root user
- [ ] Security group rules effective

### ✅ Reliability Testing
- [ ] Container auto-restart after crash
- [ ] Service auto-start after reboot
- [ ] Graceful error handling
- [ ] Log files being created
- [ ] Health checks passing

## Validation Commands

### Basic Functionality
```bash
# Health check
curl http://YOUR_EC2_IP:8000/health

# Prediction test
curl -X POST http://YOUR_EC2_IP:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"data": "test input"}'

# Web interface
curl http://YOUR_EC2_IP:8000/

# API documentation
curl http://YOUR_EC2_IP:8000/docs
```

### Performance Testing
```bash
# Response time test
time curl http://YOUR_EC2_IP:8000/health

# Concurrent requests test
for i in {1..10}; do
  curl -s http://YOUR_EC2_IP:8000/health &
done
wait

# Load testing with ab (if available)
ab -n 100 -c 10 http://YOUR_EC2_IP:8000/health
```

### System Status
```bash
# SSH into EC2 and check
ssh -i ~/.ssh/your-key.pem ec2-user@YOUR_EC2_IP

# Container status
docker-compose ps

# Service status
sudo systemctl status ai-inference-api.service

# Resource usage
docker stats --no-stream
free -m
df -h
```

## Troubleshooting Checklist

### ✅ If Health Check Fails
- [ ] Check container is running: `docker-compose ps`
- [ ] Check container logs: `docker-compose logs ai-inference-api`
- [ ] Check port binding: `netstat -tlnp | grep 8000`
- [ ] Check security group allows port 8000
- [ ] Test local connection: `curl http://localhost:8000/health`

### ✅ If Container Won't Start
- [ ] Check Docker service: `sudo systemctl status docker`
- [ ] Check build logs: `docker-compose build --no-cache`
- [ ] Check disk space: `df -h`
- [ ] Check memory: `free -m`
- [ ] Review Dockerfile and requirements.txt

### ✅ If SSH Connection Fails
- [ ] Check key file permissions: `ls -la ~/.ssh/your-key.pem`
- [ ] Verify key file path in commands
- [ ] Check security group allows port 22
- [ ] Verify instance is running: `aws ec2 describe-instances`
- [ ] Try verbose SSH: `ssh -v -i ~/.ssh/your-key.pem ec2-user@IP`

### ✅ If Performance is Poor
- [ ] Check system resources: `top`, `htop`, `iostat`
- [ ] Check container resources: `docker stats`
- [ ] Review application logs for errors
- [ ] Consider upgrading instance type
- [ ] Optimize Docker image and application code

## Documentation Checklist

### ✅ Required Documentation
- [ ] README.md with setup instructions
- [ ] HUONG_DAN_TRIEN_KHAI.md (Vietnamese guide)
- [ ] troubleshooting.md with common issues
- [ ] API documentation accessible at /docs
- [ ] Architecture diagram created
- [ ] Screenshots of working system

### ✅ Deliverables Package
- [ ] All source code organized
- [ ] Deployment scripts included
- [ ] Documentation complete
- [ ] Screenshots and proof of functionality
- [ ] System description in Vietnamese
- [ ] Submission-ready archive

## Final Validation

### ✅ Assignment Requirements Met
- [ ] AI API exposes /predict endpoint
- [ ] API returns JSON responses
- [ ] Response time under 1 second
- [ ] Error handling for invalid JSON
- [ ] Request/response logging implemented
- [ ] Simple AI model integrated
- [ ] Containerized with Docker
- [ ] Deployed on AWS EC2
- [ ] Auto-restart configured
- [ ] Web interface available
- [ ] API testable with curl/Postman
- [ ] Complete documentation provided

### ✅ Production Readiness
- [ ] Security best practices followed
- [ ] Monitoring and logging setup
- [ ] Backup and recovery procedures documented
- [ ] Performance optimized
- [ ] Cost optimization considered
- [ ] Scalability options documented

## Sign-off

**Deployment Completed By:** ________________  
**Date:** ________________  
**EC2 Instance ID:** ________________  
**Public IP:** ________________  
**Validation Status:** ✅ PASSED / ❌ FAILED  

**Notes:**
_________________________________
_________________________________
_________________________________

**Next Steps:**
- [ ] Submit assignment with all deliverables
- [ ] Schedule demonstration if required
- [ ] Plan for instance shutdown after grading
- [ ] Archive deployment for future reference

---

**Remember:** Always stop or terminate EC2 instances when not needed to avoid unnecessary charges!