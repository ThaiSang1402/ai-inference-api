#!/bin/bash
# AWS Security Group Configuration Script
# Task 11.1: Configure security groups for port 8000 access
# Requirements: 4.5, 9.3

set -e

# Configuration variables
SECURITY_GROUP_NAME="ai-inference-api-sg"
SECURITY_GROUP_DESCRIPTION="Security group for AI Inference API"
VPC_ID=""  # Will be auto-detected or can be set manually

echo "=== Configuring AWS Security Group for AI Inference API ==="

# Check if AWS CLI is installed
if ! command -v aws &> /dev/null; then
    echo "Error: AWS CLI is not installed. Please install it first."
    echo "Installation: https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html"
    exit 1
fi

# Check if AWS credentials are configured
if ! aws sts get-caller-identity &> /dev/null; then
    echo "Error: AWS credentials not configured. Please run 'aws configure' first."
    exit 1
fi

# Get default VPC ID if not specified
if [ -z "$VPC_ID" ]; then
    echo "Auto-detecting default VPC..."
    VPC_ID=$(aws ec2 describe-vpcs --filters "Name=is-default,Values=true" --query "Vpcs[0].VpcId" --output text)
    if [ "$VPC_ID" = "None" ] || [ -z "$VPC_ID" ]; then
        echo "Error: No default VPC found. Please specify VPC_ID manually in the script."
        exit 1
    fi
    echo "Using VPC: $VPC_ID"
fi

# Check if security group already exists
EXISTING_SG=$(aws ec2 describe-security-groups --filters "Name=group-name,Values=$SECURITY_GROUP_NAME" --query "SecurityGroups[0].GroupId" --output text 2>/dev/null || echo "None")

if [ "$EXISTING_SG" != "None" ] && [ -n "$EXISTING_SG" ]; then
    echo "Security group '$SECURITY_GROUP_NAME' already exists with ID: $EXISTING_SG"
    SECURITY_GROUP_ID="$EXISTING_SG"
else
    # Create security group
    echo "Creating security group: $SECURITY_GROUP_NAME"
    SECURITY_GROUP_ID=$(aws ec2 create-security-group \
        --group-name "$SECURITY_GROUP_NAME" \
        --description "$SECURITY_GROUP_DESCRIPTION" \
        --vpc-id "$VPC_ID" \
        --query "GroupId" \
        --output text)
    echo "Created security group: $SECURITY_GROUP_ID"
fi

# Add inbound rules
echo "Configuring inbound rules..."

# Rule 1: SSH access (port 22) from anywhere (for administration)
echo "Adding SSH access rule (port 22)..."
aws ec2 authorize-security-group-ingress \
    --group-id "$SECURITY_GROUP_ID" \
    --protocol tcp \
    --port 22 \
    --cidr 0.0.0.0/0 \
    --output text 2>/dev/null || echo "SSH rule may already exist"

# Rule 2: HTTP access (port 8000) from anywhere (for API access)
echo "Adding API access rule (port 8000)..."
aws ec2 authorize-security-group-ingress \
    --group-id "$SECURITY_GROUP_ID" \
    --protocol tcp \
    --port 8000 \
    --cidr 0.0.0.0/0 \
    --output text 2>/dev/null || echo "API rule may already exist"

# Rule 3: HTTPS access (port 443) - optional for future SSL
echo "Adding HTTPS access rule (port 443) - optional..."
aws ec2 authorize-security-group-ingress \
    --group-id "$SECURITY_GROUP_ID" \
    --protocol tcp \
    --port 443 \
    --cidr 0.0.0.0/0 \
    --output text 2>/dev/null || echo "HTTPS rule may already exist"

# Display security group information
echo ""
echo "=== Security Group Configuration Complete ==="
echo "Security Group ID: $SECURITY_GROUP_ID"
echo "Security Group Name: $SECURITY_GROUP_NAME"
echo "VPC ID: $VPC_ID"
echo ""
echo "Configured inbound rules:"
echo "- SSH (port 22): 0.0.0.0/0"
echo "- API (port 8000): 0.0.0.0/0"
echo "- HTTPS (port 443): 0.0.0.0/0"
echo ""
echo "To use this security group when launching an EC2 instance:"
echo "aws ec2 run-instances --security-group-ids $SECURITY_GROUP_ID ..."
echo ""
echo "Or in the AWS Console, select security group: $SECURITY_GROUP_NAME"