#!/usr/bin/env python3
"""
Validation script to check if AI Inference API is ready for deployment
Run this before deploying to ensure everything works correctly
"""

import os
import sys
import json
import subprocess
import requests
import time
from pathlib import Path

# Colors for output
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    BOLD = '\033[1m'
    END = '\033[0m'

def print_status(message, status="INFO"):
    colors = {
        "INFO": Colors.BLUE,
        "SUCCESS": Colors.GREEN,
        "WARNING": Colors.YELLOW,
        "ERROR": Colors.RED
    }
    color = colors.get(status, Colors.BLUE)
    print(f"{color}[{status}]{Colors.END} {message}")

def check_file_exists(filepath, description):
    """Check if required file exists"""
    if Path(filepath).exists():
        print_status(f"✓ {description} found", "SUCCESS")
        return True
    else:
        print_status(f"✗ {description} missing: {filepath}", "ERROR")
        return False

def check_docker_build():
    """Test Docker build process"""
    print_status("Testing Docker build...", "INFO")
    try:
        result = subprocess.run(
            ["docker", "build", "-t", "ai-inference-api-test", "."],
            capture_output=True,
            text=True,
            timeout=300
        )
        if result.returncode == 0:
            print_status("✓ Docker build successful", "SUCCESS")
            # Clean up test image
            subprocess.run(["docker", "rmi", "ai-inference-api-test"], 
                         capture_output=True)
            return True
        else:
            print_status(f"✗ Docker build failed: {result.stderr}", "ERROR")
            return False
    except subprocess.TimeoutExpired:
        print_status("✗ Docker build timeout", "ERROR")
        return False
    except FileNotFoundError:
        print_status("✗ Docker not found. Please install Docker", "ERROR")
        return False

def run_tests():
    """Run test suite"""
    print_status("Running test suite...", "INFO")
    try:
        # Run unit tests
        result = subprocess.run(
            ["python", "-m", "pytest", "tests/test_api.py", "-v"],
            capture_output=True,
            text=True
        )
        if result.returncode == 0:
            print_status("✓ Unit tests passed", "SUCCESS")
        else:
            print_status(f"✗ Unit tests failed: {result.stderr}", "ERROR")
            return False
        
        # Run property tests
        result = subprocess.run(
            ["python", "-m", "pytest", "tests/test_properties.py", "-v"],
            capture_output=True,
            text=True
        )
        if result.returncode == 0:
            print_status("✓ Property tests passed", "SUCCESS")
            return True
        else:
            print_status(f"✗ Property tests failed: {result.stderr}", "ERROR")
            return False
    except FileNotFoundError:
        print_status("✗ pytest not found. Run: pip install pytest", "ERROR")
        return False

def test_local_api():
    """Test API endpoints locally"""
    print_status("Testing local API endpoints...", "INFO")
    
    # Start server in background
    try:
        server_process = subprocess.Popen(
            ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        
        # Wait for server to start
        time.sleep(5)
        
        base_url = "http://localhost:8001"
        
        # Test health endpoint
        try:
            response = requests.get(f"{base_url}/health", timeout=10)
            if response.status_code == 200:
                print_status("✓ Health endpoint working", "SUCCESS")
            else:
                print_status(f"✗ Health endpoint failed: {response.status_code}", "ERROR")
                return False
        except requests.RequestException as e:
            print_status(f"✗ Health endpoint error: {e}", "ERROR")
            return False
        
        # Test predict endpoint
        try:
            response = requests.post(
                f"{base_url}/predict",
                json={"data": "This is a test message"},
                timeout=10
            )
            if response.status_code == 200:
                data = response.json()
                if "prediction" in data and "confidence" in data:
                    print_status("✓ Predict endpoint working", "SUCCESS")
                else:
                    print_status("✗ Predict endpoint invalid response", "ERROR")
                    return False
            else:
                print_status(f"✗ Predict endpoint failed: {response.status_code}", "ERROR")
                return False
        except requests.RequestException as e:
            print_status(f"✗ Predict endpoint error: {e}", "ERROR")
            return False
        
        # Test web interface
        try:
            response = requests.get(f"{base_url}/", timeout=10)
            if response.status_code == 200 and "html" in response.headers.get("content-type", "").lower():
                print_status("✓ Web interface working", "SUCCESS")
            else:
                print_status("✗ Web interface failed", "ERROR")
                return False
        except requests.RequestException as e:
            print_status(f"✗ Web interface error: {e}", "ERROR")
            return False
        
        return True
        
    except Exception as e:
        print_status(f"✗ Failed to start server: {e}", "ERROR")
        return False
    finally:
        # Clean up server process
        if 'server_process' in locals():
            server_process.terminate()
            server_process.wait()

def validate_render_config():
    """Validate render.yaml configuration"""
    print_status("Validating render.yaml...", "INFO")
    
    if not Path("render.yaml").exists():
        print_status("✗ render.yaml not found", "ERROR")
        return False
    
    try:
        import yaml
        with open("render.yaml", "r") as f:
            config = yaml.safe_load(f)
        
        # Check required fields
        services = config.get("services", [])
        if not services:
            print_status("✗ No services defined in render.yaml", "ERROR")
            return False
        
        service = services[0]
        required_fields = ["type", "name", "runtime", "dockerfilePath"]
        
        for field in required_fields:
            if field not in service:
                print_status(f"✗ Missing field in render.yaml: {field}", "ERROR")
                return False
        
        if service.get("runtime") != "docker":
            print_status("✗ Runtime should be 'docker'", "ERROR")
            return False
        
        if service.get("healthCheckPath") != "/health":
            print_status("✗ Health check path should be '/health'", "ERROR")
            return False
        
        print_status("✓ render.yaml configuration valid", "SUCCESS")
        return True
        
    except ImportError:
        print_status("✗ PyYAML not installed. Run: pip install pyyaml", "ERROR")
        return False
    except Exception as e:
        print_status(f"✗ Error validating render.yaml: {e}", "ERROR")
        return False

def check_git_status():
    """Check git repository status"""
    print_status("Checking git status...", "INFO")
    
    try:
        # Check if we're in a git repository
        result = subprocess.run(
            ["git", "status", "--porcelain"],
            capture_output=True,
            text=True
        )
        
        if result.returncode != 0:
            print_status("✗ Not in a git repository", "ERROR")
            return False
        
        # Check for uncommitted changes
        if result.stdout.strip():
            print_status("⚠ You have uncommitted changes", "WARNING")
            print("Uncommitted files:")
            for line in result.stdout.strip().split('\n'):
                print(f"  {line}")
            return True
        else:
            print_status("✓ No uncommitted changes", "SUCCESS")
            return True
            
    except FileNotFoundError:
        print_status("✗ Git not found", "ERROR")
        return False

def main():
    """Main validation function"""
    print(f"{Colors.BOLD}🚀 AI Inference API - Pre-Deployment Validation{Colors.END}")
    print("=" * 60)
    
    all_checks_passed = True
    
    # Check required files
    print(f"\n{Colors.BOLD}📁 File Structure Check{Colors.END}")
    required_files = [
        ("Dockerfile", "Docker configuration"),
        ("requirements.txt", "Python dependencies"),
        ("render.yaml", "Render configuration"),
        ("app/main.py", "FastAPI application"),
        ("app/api/endpoints.py", "API endpoints"),
        ("app/models/inference.py", "Inference engine"),
        ("app/static/index.html", "Web interface"),
        ("tests/test_api.py", "Unit tests"),
        ("tests/test_properties.py", "Property tests"),
        ("README.md", "Documentation")
    ]
    
    for filepath, description in required_files:
        if not check_file_exists(filepath, description):
            all_checks_passed = False
    
    # Validate render.yaml
    print(f"\n{Colors.BOLD}⚙️ Configuration Validation{Colors.END}")
    if not validate_render_config():
        all_checks_passed = False
    
    # Check git status
    print(f"\n{Colors.BOLD}📝 Git Repository Check{Colors.END}")
    check_git_status()  # This is just informational
    
    # Run tests
    print(f"\n{Colors.BOLD}🧪 Test Suite{Colors.END}")
    if not run_tests():
        all_checks_passed = False
    
    # Test local API
    print(f"\n{Colors.BOLD}🌐 Local API Test{Colors.END}")
    if not test_local_api():
        all_checks_passed = False
    
    # Docker build test (optional)
    print(f"\n{Colors.BOLD}🐳 Docker Build Test{Colors.END}")
    docker_ok = check_docker_build()
    if not docker_ok:
        print_status("Docker build failed, but deployment might still work on Render", "WARNING")
    
    # Final summary
    print(f"\n{Colors.BOLD}📋 Validation Summary{Colors.END}")
    print("=" * 60)
    
    if all_checks_passed:
        print_status("🎉 All critical checks passed! Ready for deployment", "SUCCESS")
        print(f"\n{Colors.BOLD}Next Steps:{Colors.END}")
        print("1. Commit any remaining changes: git add . && git commit -m 'Ready for deployment'")
        print("2. Push to GitHub: git push origin main")
        print("3. Go to https://dashboard.render.com")
        print("4. Create new Web Service and connect your repository")
        print("5. Render will automatically use render.yaml configuration")
        return 0
    else:
        print_status("❌ Some checks failed. Please fix issues before deployment", "ERROR")
        return 1

if __name__ == "__main__":
    sys.exit(main())