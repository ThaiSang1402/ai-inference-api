#!/usr/bin/env python3
"""
Test script to demonstrate security and rate limiting features
"""

import requests
import time
import json
from concurrent.futures import ThreadPoolExecutor, as_completed

# Test configuration
BASE_URL = "http://localhost:8000"
PREDICT_URL = f"{BASE_URL}/predict"

def test_input_sanitization():
    """Test input sanitization features"""
    print("=== Testing Input Sanitization ===")
    
    # Test cases with potentially malicious input
    test_cases = [
        {
            "name": "XSS attempt",
            "data": "<script>alert('xss')</script>This is a test"
        },
        {
            "name": "SQL injection attempt", 
            "data": "'; DROP TABLE users; --"
        },
        {
            "name": "Control characters",
            "data": "Test\x00\x01\x02with\x1fcontrol\x7fchars"
        },
        {
            "name": "Very long input",
            "data": "A" * 15000  # Exceeds 10k limit
        },
        {
            "name": "Normal input",
            "data": "This is a normal test input"
        }
    ]
    
    for test_case in test_cases:
        print(f"\nTesting: {test_case['name']}")
        try:
            response = requests.post(PREDICT_URL, json={"data": test_case["data"]})
            print(f"Status: {response.status_code}")
            if response.status_code == 200:
                result = response.json()
                print(f"Prediction: {result.get('prediction', 'N/A')}")
                print(f"Confidence: {result.get('confidence', 'N/A')}")
            else:
                print(f"Error: {response.json().get('detail', 'Unknown error')}")
        except Exception as e:
            print(f"Request failed: {e}")

def test_rate_limiting():
    """Test rate limiting functionality"""
    print("\n=== Testing Rate Limiting ===")
    
    def make_request(i):
        """Make a single request"""
        try:
            response = requests.post(PREDICT_URL, json={"data": f"Test request {i}"})
            return {
                "request_id": i,
                "status_code": response.status_code,
                "success": response.status_code == 200,
                "rate_limited": response.status_code == 429
            }
        except Exception as e:
            return {
                "request_id": i,
                "status_code": None,
                "success": False,
                "error": str(e)
            }
    
    # Send many requests quickly to trigger rate limiting
    print("Sending 35 requests rapidly to test rate limiting (limit: 30/minute)...")
    
    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = [executor.submit(make_request, i) for i in range(35)]
        results = [future.result() for future in as_completed(futures)]
    
    # Analyze results
    successful = sum(1 for r in results if r["success"])
    rate_limited = sum(1 for r in results if r.get("rate_limited", False))
    
    print(f"Total requests: {len(results)}")
    print(f"Successful: {successful}")
    print(f"Rate limited (429): {rate_limited}")
    print(f"Rate limiting working: {'Yes' if rate_limited > 0 else 'No'}")

def test_error_message_sanitization():
    """Test error message sanitization"""
    print("\n=== Testing Error Message Sanitization ===")
    
    # Test with invalid JSON to trigger error handling
    try:
        response = requests.post(PREDICT_URL, data="invalid json")
        print(f"Status: {response.status_code}")
        if response.status_code >= 400:
            error_msg = response.json().get('detail', 'No detail')
            print(f"Error message: {error_msg}")
            
            # Check if error message contains sensitive information
            sensitive_indicators = ['/app/', '/usr/', 'File "', 'line ']
            has_sensitive = any(indicator in error_msg for indicator in sensitive_indicators)
            print(f"Contains sensitive info: {'Yes' if has_sensitive else 'No'}")
    except Exception as e:
        print(f"Request failed: {e}")

def main():
    """Run all security tests"""
    print("Security Features Test Suite")
    print("=" * 50)
    
    # Check if server is running
    try:
        response = requests.get(f"{BASE_URL}/health")
        if response.status_code != 200:
            print("Server is not running or not healthy!")
            return
        print("Server is running and healthy")
    except Exception as e:
        print(f"Cannot connect to server: {e}")
        print("Please start the server with: uvicorn app.main:app --host 0.0.0.0 --port 8000")
        return
    
    # Run tests
    test_input_sanitization()
    test_rate_limiting()
    test_error_message_sanitization()
    
    print("\n" + "=" * 50)
    print("Security testing completed!")

if __name__ == "__main__":
    main()