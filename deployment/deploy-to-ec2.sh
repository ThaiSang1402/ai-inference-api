#!/bin/bash
# Complete deployment script for AI Inference API to EC2
# Task 11.1: Complete deployment automation
# Requirements: 4.1, 4.2, 4.3, 4.4

set -e

# Configuration
INSTANCE_TYPE="t2.micro"  # Free tier eligible
AMI_ID="ami-0c02fb55956c7d316"  # Amazon Linux 2 (update as needed)
KEY_NAME=""  # Set your key pair name
SECURITY_GROUP_NAME="ai-inference-api-sg"
INSTANCE_NAME="ai-inference-api-server"

echo "=== AI Inference API EC2 Deployment Script ==="

# Check prerequisites
if [ -z "$KEY_NAME" ]; then
    echo "Error: Please set KEY_NAME variable with your EC2 key pair name"
    exit 1
fi

if ! command -v aws &> /dev/null; then
    echo "Error: AWS CLI is not installed"
    exit 1
fi

if ! aws sts get-caller-identity &> /dev/null; then
    echo "Error: AWS credentials not configured"
    exit 1
fi

# Get security group ID
echo "Getting security group ID..."
SECURITY_GROUP_ID=$(aws ec2 describe-security-groups \
    --filters "Name=group-name,Values=$SECURITY_GROUP_NAME" \
    --query "SecurityGroups[0].GroupId" \
    --output text)

if [ "$SECURITY_GROUP_ID" = "None" ]; then
    echo "Error: Security group '$SECURITY_GROUP_NAME' not found."
    echo "Please run configure-security-group.sh first."
    exit 1
fi

echo "Using security group: $SECURITY_GROUP_ID"

# Create user data script for automatic setup
USER_DATA=$(cat << 'EOF'
#!/bin/bash
yum update -y
yum install -y docker git

# Start Docker
systemctl start docker
systemctl enable docker
usermod -a -G docker ec2-user

# Install Docker Compose
curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
chmod +x /usr/local/bin/docker-compose

# Create application directory
mkdir -p /home/ec2-user/ai-inference-api
chown ec2-user:ec2-user /home/ec2-user/ai-inference-api

# Create a simple docker-compose.yml for deployment
cat > /home/ec2-user/ai-inference-api/docker-compose.yml << 'COMPOSE_EOF'
version: '3.8'
services:
  ai-inference-api:
    image: ai-inference-api:latest
    container_name: ai-inference-api
    ports:
      - "8000:8000"
    environment:
      - PYTHONPATH=/app
      - LOG_LEVEL=INFO
      - ENVIRONMENT=production
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "python", "-c", "import requests; requests.get('http://localhost:8000/health', timeout=5)"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 30s
COMPOSE_EOF

# Create systemd service
cat > /etc/systemd/system/ai-inference-api.service << 'SERVICE_EOF'
[Unit]
Description=AI Inference API Container
Requires=docker.service
After=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=/home/ec2-user/ai-inference-api
ExecStart=/usr/local/bin/docker-compose up -d
ExecStop=/usr/local/bin/docker-compose down
TimeoutStartSec=0
User=ec2-user
Group=docker

[Install]
WantedBy=multi-user.target
SERVICE_EOF

systemctl daemon-reload
systemctl enable ai-inference-api.service

# Create deployment status file
echo "EC2 setup completed at $(date)" > /home/ec2-user/deployment-status.txt
chown ec2-user:ec2-user /home/ec2-user/deployment-status.txt
EOF
)

# Launch EC2 instance
echo "Launching EC2 instance..."
INSTANCE_ID=$(aws ec2 run-instances \
    --image-id "$AMI_ID" \
    --count 1 \
    --instance-type "$INSTANCE_TYPE" \
    --key-name "$KEY_NAME" \
    --security-group-ids "$SECURITY_GROUP_ID" \
    --user-data "$USER_DATA" \
    --tag-specifications "ResourceType=instance,Tags=[{Key=Name,Value=$INSTANCE_NAME}]" \
    --query "Instances[0].InstanceId" \
    --output text)

echo "Instance launched: $INSTANCE_ID"

# Wait for instance to be running
echo "Waiting for instance to be running..."
aws ec2 wait instance-running --instance-ids "$INSTANCE_ID"

# Get public IP
PUBLIC_IP=$(aws ec2 describe-instances \
    --instance-ids "$INSTANCE_ID" \
    --query "Reservations[0].Instances[0].PublicIpAddress" \
    --output text)

echo ""
echo "=== Deployment Complete ==="
echo "Instance ID: $INSTANCE_ID"
echo "Public IP: $PUBLIC_IP"
echo "SSH Command: ssh -i ~/.ssh/$KEY_NAME.pem ec2-user@$PUBLIC_IP"
echo ""
echo "The instance is being configured automatically."
echo "Wait 5-10 minutes for setup to complete, then:"
echo ""
echo "1. SSH into the instance"
echo "2. Upload your Docker image or build it on the instance"
echo "3. Start the service: sudo systemctl start ai-inference-api.service"
echo ""
echo "API will be available at: http://$PUBLIC_IP:8000"
echo "Health check: http://$PUBLIC_IP:8000/health"
echo ""
echo "To check deployment status:"
echo "ssh -i ~/.ssh/$KEY_NAME.pem ec2-user@$PUBLIC_IP 'cat deployment-status.txt'"