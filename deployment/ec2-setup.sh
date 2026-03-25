#!/bin/bash
# AWS EC2 Setup Script for AI Inference API
# Task 11.1: Create deployment scripts for EC2 setup
# Requirements: 4.1, 4.3, 4.4, 4.5

set -e

echo "=== AI Inference API EC2 Setup Script ==="
echo "This script will install Docker and configure the EC2 instance"

# Update system packages
echo "Updating system packages..."
sudo yum update -y

# Install Docker
echo "Installing Docker..."
sudo yum install -y docker

# Start Docker service
echo "Starting Docker service..."
sudo systemctl start docker
sudo systemctl enable docker

# Add ec2-user to docker group
echo "Adding ec2-user to docker group..."
sudo usermod -a -G docker ec2-user

# Install Docker Compose
echo "Installing Docker Compose..."
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Create application directory
echo "Creating application directory..."
mkdir -p /home/ec2-user/ai-inference-api
cd /home/ec2-user/ai-inference-api

# Create systemd service for auto-restart
echo "Creating systemd service for auto-restart..."
sudo tee /etc/systemd/system/ai-inference-api.service > /dev/null <<EOF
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
EOF

# Enable the service
sudo systemctl daemon-reload
sudo systemctl enable ai-inference-api.service

# Create logs directory
mkdir -p /home/ec2-user/ai-inference-api/logs

# Set proper permissions
sudo chown -R ec2-user:ec2-user /home/ec2-user/ai-inference-api

echo "=== EC2 Setup Complete ==="
echo "Docker version: $(docker --version)"
echo "Docker Compose version: $(docker-compose --version)"
echo ""
echo "Next steps:"
echo "1. Upload your application files to /home/ec2-user/ai-inference-api/"
echo "2. Run: sudo systemctl start ai-inference-api.service"
echo "3. Check status: sudo systemctl status ai-inference-api.service"
echo "4. View logs: docker-compose logs -f"
echo ""
echo "The API will be available at: http://$(curl -s http://169.254.169.254/latest/meta-data/public-ipv4):8000"