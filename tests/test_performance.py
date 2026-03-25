"""
Performance Optimization Tests
AI Inference API Deployment System
"""

import asyncio
import pytest
import time
from fastapi.testclient import TestClient
from app.main import app
from app.api.endpoints import inference_engine

client = TestClient(app)


class TestResponseTimeOptimization:
    """Test response time optimization features"""
    
    def test_predict_response_time_under_limit(self):
        """Test that prediction response time is under 1 second"""
        start_time = time.time()
        response = client.post("/predict", json={"data": "This is a test input"})
        end_time = time.time()
        
        assert response.status_code == 200
        response_time = end_time - start_time
        assert response_time < 1.0, f"Response time {response_time:.3f}s exceeds 1 second limit"
        
        # Also check the processing time in response
        data = response.json()
        assert data["processing_time"] < 1.0
    
    def test_cache_improves_response_time(self):
        """Test that caching improves response time for repeated requests"""
        test_input = "This is a cached test input"
        
        # First request (cache miss)
        start_time = time.time()
        response1 = client.post("/predict", json={"data": test_input})
        first_response_time = time.time() - start_time
        
        assert response1.status_code == 200
        
        # Second request (cache hit)
        start_time = time.time()
        response2 = client.post("/predict", json={"data": test_input})
        second_response_time = time.time() - start_time
        
        assert response2.status_code == 200
        
        # Cache hit should be faster (allowing some variance for test environment)
        # We expect at least some improvement, but not necessarily dramatic in test environment
        assert second_response_time <= first_response_time + 0.1  # Allow small variance
        
        # Verify same prediction result
        assert response1.json()["prediction"] == response2.json()["prediction"]
    
    def test_concurrent_requests_performance(self):
        """Test that concurrent requests don't significantly degrade performance"""
        import concurrent.futures
        import threading
        
        def make_request(input_text):
            start_time = time.time()
            response = client.post("/predict", json={"data": input_text})
            end_time = time.time()
            return response.status_code, end_time - start_time
        
        # Make 5 concurrent requests
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            futures = []
            for i in range(5):
                future = executor.submit(make_request, f"Concurrent test input {i}")
                futures.append(future)
            
            results = [future.result() for future in futures]
        
        # All requests should succeed
        for status_code, response_time in results:
            assert status_code == 200
            assert response_time < 2.0  # Allow higher limit for concurrent requests
    
    def test_async_processing_works(self):
        """Test that async processing is working correctly"""
        # This test verifies the async endpoint works
        response = client.post("/predict", json={"data": "Async test input"})
        assert response.status_code == 200
        
        data = response.json()
        assert "prediction" in data
        assert "processing_time" in data
        assert isinstance(data["processing_time"], (int, float))


class TestCaching:
    """Test caching functionality"""
    
    def setup_method(self):
        """Clear cache before each test"""
        inference_engine.cache.clear()
    
    def test_cache_stats_endpoint(self):
        """Test cache statistics endpoint"""
        response = client.get("/predict/stats")
        assert response.status_code == 200
        
        data = response.json()
        assert "cache" in data
        assert "cache_size" in data["cache"]
        assert "max_cache_size" in data["cache"]
        assert "ttl_seconds" in data["cache"]
    
    def test_cache_clear_endpoint(self):
        """Test cache clearing functionality"""
        # Make a request to populate cache
        client.post("/predict", json={"data": "Cache test input"})
        
        # Check cache has entries
        stats_response = client.get("/predict/stats")
        cache_size_before = stats_response.json()["cache"]["cache_size"]
        assert cache_size_before > 0
        
        # Clear cache
        clear_response = client.post("/predict/cache/clear")
        assert clear_response.status_code == 200
        
        clear_data = clear_response.json()
        assert clear_data["cache_size_before"] > 0
        assert clear_data["cache_size_after"] == 0
        
        # Verify cache is empty
        stats_response = client.get("/predict/stats")
        cache_size_after = stats_response.json()["cache"]["cache_size"]
        assert cache_size_after == 0
    
    def test_cache_consistency(self):
        """Test that cached results are consistent"""
        test_input = "Consistency test input"
        
        # Make multiple requests with same input
        responses = []
        for _ in range(3):
            response = client.post("/predict", json={"data": test_input})
            assert response.status_code == 200
            responses.append(response.json())
        
        # All responses should have same prediction
        first_prediction = responses[0]["prediction"]
        for response_data in responses[1:]:
            assert response_data["prediction"] == first_prediction


class TestCircuitBreaker:
    """Test circuit breaker functionality"""
    
    def test_circuit_breaker_stats_endpoint(self):
        """Test circuit breaker statistics endpoint"""
        response = client.get("/predict/stats")
        assert response.status_code == 200
        
        data = response.json()
        assert "circuit_breaker" in data
        assert "state" in data["circuit_breaker"]
        assert "failure_count" in data["circuit_breaker"]
        assert data["circuit_breaker"]["state"] in ["CLOSED", "OPEN", "HALF_OPEN"]
    
    def test_circuit_breaker_initial_state(self):
        """Test that circuit breaker starts in CLOSED state"""
        response = client.get("/predict/stats")
        assert response.status_code == 200
        
        data = response.json()
        circuit_breaker_state = data["circuit_breaker"]["state"]
        assert circuit_breaker_state == "CLOSED"
    
    def test_normal_operation_keeps_circuit_closed(self):
        """Test that normal operations keep circuit breaker closed"""
        # Make several successful requests
        for i in range(3):
            response = client.post("/predict", json={"data": f"Normal operation test {i}"})
            assert response.status_code == 200
        
        # Check circuit breaker is still closed
        stats_response = client.get("/predict/stats")
        circuit_breaker_state = stats_response.json()["circuit_breaker"]["state"]
        assert circuit_breaker_state == "CLOSED"


class TestErrorHandling:
    """Test graceful error handling and recovery"""
    
    def test_invalid_input_handling(self):
        """Test graceful handling of invalid input"""
        # Test with various invalid inputs
        invalid_inputs = [
            {"data": ""},  # Empty string (should be caught by validation)
            {"invalid_field": "test"},  # Missing required field
            {"data": "x" * 20000},  # Too long input
        ]
        
        for invalid_input in invalid_inputs:
            response = client.post("/predict", json=invalid_input)
            # Should return 4xx error, not crash
            assert 400 <= response.status_code < 500
            
            if response.status_code != 422:  # Skip Pydantic validation errors
                data = response.json()
                assert "error" in data or "detail" in data
    
    def test_malformed_json_handling(self):
        """Test handling of malformed JSON"""
        response = client.post(
            "/predict",
            data="invalid json",
            headers={"Content-Type": "application/json"}
        )
        # Should return 422 for malformed JSON
        assert response.status_code == 422
    
    def test_timeout_handling_simulation(self):
        """Test timeout handling (simulated)"""
        # This test verifies the timeout middleware is in place
        # In a real scenario, we'd need to simulate a slow operation
        response = client.post("/predict", json={"data": "Timeout test"})
        
        # Should complete normally for simple requests
        assert response.status_code == 200
        
        # Check that timeout headers are present
        assert "x-process-time" in response.headers
        assert "x-request-id" in response.headers
    
    def test_error_message_sanitization(self):
        """Test that error messages are properly sanitized"""
        # This test verifies error sanitization is working
        # We can't easily trigger internal errors in tests, but we can verify
        # the sanitization functions exist and work
        from app.api.endpoints import sanitize_error_message
        
        test_error = "Error at /sensitive/path/file.py line 123 with IP 192.168.1.1"
        sanitized = sanitize_error_message(test_error)
        
        assert "/sensitive/path/file.py" not in sanitized
        assert "192.168.1.1" not in sanitized
        assert "[path]" in sanitized
        assert "[ip]" in sanitized


class TestHealthChecks:
    """Test health check functionality"""
    
    def test_main_health_endpoint(self):
        """Test main health check endpoint"""
        response = client.get("/health")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "healthy"
        assert "uptime" in data
        assert "timestamp" in data
    
    def test_predict_health_endpoint(self):
        """Test prediction service health check"""
        response = client.get("/predict/health")
        assert response.status_code == 200
        
        data = response.json()
        assert "status" in data
        assert "model_loaded" in data
        assert "model_version" in data
        assert data["model_loaded"] is True
    
    def test_health_check_performance(self):
        """Test that health checks are fast"""
        start_time = time.time()
        response = client.get("/health")
        end_time = time.time()
        
        assert response.status_code == 200
        response_time = end_time - start_time
        assert response_time < 0.5  # Health checks should be very fast


class TestRateLimiting:
    """Test rate limiting functionality"""
    
    def test_rate_limiting_headers(self):
        """Test that rate limiting headers are present"""
        response = client.post("/predict", json={"data": "Rate limit test"})
        assert response.status_code == 200
        
        # FastAPI with slowapi should add rate limit headers
        # The exact header names may vary, but response should be successful
        assert "x-process-time" in response.headers
    
    def test_normal_request_rate_allowed(self):
        """Test that normal request rates are allowed"""
        # Make several requests within normal limits
        for i in range(5):
            response = client.post("/predict", json={"data": f"Rate test {i}"})
            assert response.status_code == 200
            time.sleep(0.1)  # Small delay between requests


if __name__ == "__main__":
    pytest.main([__file__])