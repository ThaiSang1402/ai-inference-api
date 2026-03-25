#!/bin/bash

# Deploy AI Inference API to Render
# This script helps prepare and deploy the application to Render platform

set -e

echo "🚀 Preparing AI Inference API for Render deployment..."

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if we're in the right directory
if [ ! -f "Dockerfile" ]; then
    print_error "Dockerfile not found. Please run this script from the ai-inference-api directory."
    exit 1
fi

if [ ! -f "requirements.txt" ]; then
    print_error "requirements.txt not found. Please ensure you're in the correct directory."
    exit 1
fi

print_status "Validating project structure..."

# Check required files
required_files=("Dockerfile" "requirements.txt" "render.yaml" "app/main.py" "app/api/endpoints.py")
for file in "${required_files[@]}"; do
    if [ ! -f "$file" ]; then
        print_error "Required file missing: $file"
        exit 1
    fi
done

print_success "All required files found ✓"

# Validate Dockerfile
print_status "Validating Dockerfile..."
if grep -q "FROM python:" Dockerfile && grep -q "EXPOSE 8000" Dockerfile; then
    print_success "Dockerfile validation passed ✓"
else
    print_error "Dockerfile validation failed. Please check Dockerfile content."
    exit 1
fi

# Validate render.yaml
print_status "Validating render.yaml configuration..."
if grep -q "runtime: docker" render.yaml && grep -q "healthCheckPath: /health" render.yaml; then
    print_success "render.yaml validation passed ✓"
else
    print_error "render.yaml validation failed. Please check configuration."
    exit 1
fi

# Test local build (optional)
read -p "Do you want to test Docker build locally? (y/n): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    print_status "Testing Docker build locally..."
    if docker build -t ai-inference-api-test . > /dev/null 2>&1; then
        print_success "Local Docker build successful ✓"
        docker rmi ai-inference-api-test > /dev/null 2>&1
    else
        print_warning "Local Docker build failed. This might still work on Render."
    fi
fi

# Check git status
print_status "Checking git status..."
if git status --porcelain | grep -q .; then
    print_warning "You have uncommitted changes. Consider committing them before deployment."
    git status --short
    echo
    read -p "Do you want to commit changes now? (y/n): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        read -p "Enter commit message: " commit_msg
        git add .
        git commit -m "$commit_msg"
        print_success "Changes committed ✓"
    fi
fi

# Check if we're on main branch
current_branch=$(git branch --show-current)
if [ "$current_branch" != "main" ] && [ "$current_branch" != "master" ]; then
    print_warning "You're not on main/master branch. Current branch: $current_branch"
    read -p "Do you want to switch to main branch? (y/n): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        git checkout main 2>/dev/null || git checkout master 2>/dev/null || {
            print_error "Could not switch to main/master branch"
            exit 1
        }
        print_success "Switched to main branch ✓"
    fi
fi

# Push to remote
print_status "Pushing to remote repository..."
if git push origin $(git branch --show-current); then
    print_success "Code pushed to remote repository ✓"
else
    print_error "Failed to push to remote repository"
    exit 1
fi

# Generate deployment summary
echo
echo "📋 Deployment Summary:"
echo "======================"
echo "Project: AI Inference API"
echo "Runtime: Docker"
echo "Port: 8000"
echo "Health Check: /health"
echo "Branch: $(git branch --show-current)"
echo "Last Commit: $(git log -1 --pretty=format:'%h - %s (%cr)')"
echo

# Provide next steps
echo "🎯 Next Steps:"
echo "=============="
echo "1. Go to https://dashboard.render.com"
echo "2. Click 'New +' → 'Web Service'"
echo "3. Connect your GitHub repository"
echo "4. Select this repository and branch: $(git branch --show-current)"
echo "5. Render will automatically detect render.yaml configuration"
echo "6. Click 'Create Web Service'"
echo
echo "📱 After deployment, your API will be available at:"
echo "   https://ai-inference-api-xxxx.onrender.com"
echo
echo "🔍 Test endpoints:"
echo "   Health: https://your-url.onrender.com/health"
echo "   Predict: https://your-url.onrender.com/predict"
echo "   Web UI: https://your-url.onrender.com/"
echo "   API Docs: https://your-url.onrender.com/docs"
echo

# Optional: Open Render dashboard
read -p "Do you want to open Render dashboard in browser? (y/n): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    if command -v xdg-open > /dev/null; then
        xdg-open "https://dashboard.render.com"
    elif command -v open > /dev/null; then
        open "https://dashboard.render.com"
    elif command -v start > /dev/null; then
        start "https://dashboard.render.com"
    else
        print_status "Please manually open: https://dashboard.render.com"
    fi
fi

print_success "🎉 Deployment preparation completed!"
print_status "Your code is ready for Render deployment."

echo
echo "💡 Tips:"
echo "- Render free tier sleeps after 15 minutes of inactivity"
echo "- First deployment may take 5-10 minutes"
echo "- Check deployment logs in Render dashboard if issues occur"
echo "- Use render.yaml for configuration management"