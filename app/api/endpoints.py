"""
API Routes and Endpoints
AI Inference API Deployment System
"""

import asyncio
import hashlib
import time
import logging
import re
import html
import traceback
import uuid
from datetime import datetime
from typing import Dict, Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.models.inference import (
    PredictionRequest, 
    PredictionResponse, 
    ErrorResponse,
    ModelCache,
    CircuitBreaker,
    retry_with_exponential_backoff
)

logger = logging.getLogger(__name__)

# Create API router
router = APIRouter()

# Initialize rate limiter
limiter = Limiter(key_func=get_remote_address)


class SimpleInferenceEngine:
    """Simple rule-based inference engine with performance optimizations"""
    
    def __init__(self):
        """Initialize the inference engine with caching and circuit breaker"""
        self.model_version = "1.0"
        self.keywords = {
            "positive": ["good", "great", "excellent", "amazing", "wonderful", "fantastic", "love", "best"],
            "negative": ["bad", "terrible", "awful", "hate", "worst", "horrible", "disgusting"],
            "neutral": ["okay", "fine", "normal", "average", "standard"]
        }
        
        # Performance optimizations
        self.cache = ModelCache(max_size=1000, ttl_seconds=300)  # 5 minute TTL
        self.circuit_breaker = CircuitBreaker(failure_threshold=5, timeout_seconds=60)
        
        logger.info("Simple Inference Engine initialized with caching and circuit breaker")
    
    def _generate_cache_key(self, input_data: str) -> str:
        """Generate cache key for input data"""
        # Use hash of input for consistent caching
        return hashlib.md5(input_data.encode('utf-8')).hexdigest()
    
    async def _predict_internal(self, input_data: str) -> Dict[str, Any]:
        """Internal prediction logic with potential for async operations"""
        try:
            # Simulate async processing (could be replaced with actual async ML inference)
            await asyncio.sleep(0.001)  # Minimal delay to simulate async work
            
            # Convert to lowercase for matching
            text_lower = input_data.lower()
            
            # Count keyword matches
            positive_count = sum(1 for word in self.keywords["positive"] if word in text_lower)
            negative_count = sum(1 for word in self.keywords["negative"] if word in text_lower)
            neutral_count = sum(1 for word in self.keywords["neutral"] if word in text_lower)
            
            # Determine prediction based on keyword counts
            if positive_count > negative_count and positive_count > neutral_count:
                prediction = "positive"
                confidence = min(0.9, 0.5 + (positive_count * 0.1))
            elif negative_count > positive_count and negative_count > neutral_count:
                prediction = "negative"
                confidence = min(0.9, 0.5 + (negative_count * 0.1))
            elif neutral_count > 0:
                prediction = "neutral"
                confidence = min(0.8, 0.4 + (neutral_count * 0.1))
            else:
                # Default case - no keywords found
                prediction = "neutral"
                confidence = 0.3
            
            return {
                "prediction": prediction,
                "confidence": confidence
            }
            
        except Exception as e:
            logger.error(f"Internal prediction error: {str(e)}", exc_info=True)
            raise
    
    async def predict(self, input_data: str) -> Dict[str, Any]:
        """
        Perform prediction on input data with caching and circuit breaker
        
        Args:
            input_data: String input from user
            
        Returns:
            dict: Prediction result with confidence score
        """
        # Generate cache key
        cache_key = self._generate_cache_key(input_data)
        
        # Check cache first
        cached_result = self.cache.get(cache_key)
        if cached_result:
            logger.debug(f"Cache hit for prediction", extra={"cache_key": cache_key})
            return cached_result
        
        # Check circuit breaker
        if not self.circuit_breaker.can_execute():
            logger.warning(
                "Circuit breaker is OPEN, using fallback prediction",
                extra={
                    "circuit_breaker_state": self.circuit_breaker.state,
                    "failure_count": self.circuit_breaker.failure_count
                }
            )
            # Return fallback prediction when circuit breaker is open
            return {
                "prediction": "neutral (fallback)",
                "confidence": 0.1
            }
        
        try:
            # Use retry logic with exponential backoff
            async def prediction_with_retry():
                return await self._predict_internal(input_data)
            
            result = await retry_with_exponential_backoff(
                prediction_with_retry,
                max_retries=2,
                base_delay=0.1,
                max_delay=1.0
            )
            
            # Record success in circuit breaker
            self.circuit_breaker.record_success()
            
            # Cache the result
            self.cache.set(cache_key, result)
            
            # Log successful prediction processing
            logger.debug(
                f"Model prediction processed successfully",
                extra={
                    "model_version": self.model_version,
                    "input_length": len(input_data),
                    "prediction": result["prediction"],
                    "confidence": result["confidence"],
                    "cache_key": cache_key,
                    "circuit_breaker_state": self.circuit_breaker.state
                }
            )
            
            return result
            
        except Exception as e:
            # Record failure in circuit breaker
            self.circuit_breaker.record_failure()
            
            # Log detailed error information for model failures
            logger.error(
                f"Model prediction failed: {str(e)}",
                extra={
                    "model_version": self.model_version,
                    "input_length": len(input_data) if input_data else 0,
                    "error_type": type(e).__name__,
                    "stack_trace": traceback.format_exc(),
                    "circuit_breaker_state": self.circuit_breaker.state,
                    "failure_count": self.circuit_breaker.failure_count
                },
                exc_info=True
            )
            
            # Return default error prediction instead of raising exception
            return {
                "prediction": "error - unable to process input",
                "confidence": 0.0
            }
    
    def health_check(self) -> bool:
        """Check if model is ready"""
        return True
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        return {
            "cache_size": len(self.cache.cache),
            "max_cache_size": self.cache.max_size,
            "ttl_seconds": self.cache.ttl_seconds
        }
    
    def get_circuit_breaker_stats(self) -> Dict[str, Any]:
        """Get circuit breaker statistics"""
        state = self.circuit_breaker.get_state()
        return {
            "state": state.state,
            "failure_count": state.failure_count,
            "success_count": state.success_count,
            "last_failure_time": state.last_failure_time.isoformat() if state.last_failure_time else None
        }


# Initialize inference engine
inference_engine = SimpleInferenceEngine()


def sanitize_input(input_data: str) -> str:
    """
    Sanitize input data to prevent injection attacks
    
    Args:
        input_data: Raw input string
        
    Returns:
        str: Sanitized input string
    """
    if not input_data:
        return ""
    
    # HTML escape to prevent XSS
    sanitized = html.escape(input_data)
    
    # Remove potentially dangerous characters and patterns
    # Remove null bytes
    sanitized = sanitized.replace('\x00', '')
    
    # Remove control characters except newlines and tabs
    sanitized = re.sub(r'[\x01-\x08\x0B\x0C\x0E-\x1F\x7F]', '', sanitized)
    
    # Limit length to prevent DoS
    if len(sanitized) > 10000:
        sanitized = sanitized[:10000]
    
    return sanitized.strip()


def sanitize_error_message(error_msg: str) -> str:
    """
    Sanitize error messages to prevent information disclosure
    
    Args:
        error_msg: Raw error message
        
    Returns:
        str: Sanitized error message
    """
    # Remove file paths
    sanitized = re.sub(r'/[^\s]*', '[path]', error_msg)
    
    # Remove IP addresses
    sanitized = re.sub(r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b', '[ip]', sanitized)
    
    # Remove stack trace information
    sanitized = re.sub(r'File "[^"]*", line \d+', '[file info]', sanitized)
    
    # Remove sensitive keywords
    sensitive_patterns = [
        r'password[=:]\s*\S+',
        r'token[=:]\s*\S+',
        r'key[=:]\s*\S+',
        r'secret[=:]\s*\S+'
    ]
    
    for pattern in sensitive_patterns:
        sanitized = re.sub(pattern, '[redacted]', sanitized, flags=re.IGNORECASE)
    
    return sanitized


@router.post("/predict", response_model=PredictionResponse)
@limiter.limit("30/minute")  # Rate limit: 30 requests per minute per IP
async def predict(request: Request, prediction_request: PredictionRequest) -> PredictionResponse:
    """
    Predict endpoint for AI inference with performance optimizations
    
    Args:
        request: FastAPI request object for rate limiting and logging
        prediction_request: Prediction request with input data
        
    Returns:
        PredictionResponse: Prediction result with metadata
    """
    start_time = time.time()
    request_id = getattr(request.state, 'request_id', str(uuid.uuid4()))
    
    try:
        # Extract client information
        client_ip = request.client.host if request.client else "unknown"
        user_agent = request.headers.get("user-agent", "unknown")
        
        # Log incoming prediction request with structured data
        logger.info(
            f"Prediction request received",
            extra={
                "request_id": request_id,
                "client_ip": client_ip,
                "endpoint": "/predict",
                "method": "POST",
                "input_size": len(prediction_request.data),
                "user_agent": user_agent
            }
        )
        
        # Sanitize input data
        sanitized_data = sanitize_input(prediction_request.data)
        
        # Additional validation after sanitization
        if not sanitized_data:
            error_msg = "Input data is empty after sanitization"
            logger.warning(
                f"Validation failed: {error_msg}",
                extra={
                    "request_id": request_id,
                    "client_ip": client_ip,
                    "endpoint": "/predict",
                    "error_type": "ValidationError",
                    "original_input_size": len(prediction_request.data)
                }
            )
            raise HTTPException(status_code=400, detail=error_msg)
        
        if len(sanitized_data) > 10000:
            error_msg = "Input data too long. Maximum 10,000 characters allowed."
            logger.warning(
                f"Validation failed: {error_msg}",
                extra={
                    "request_id": request_id,
                    "client_ip": client_ip,
                    "endpoint": "/predict",
                    "error_type": "ValidationError",
                    "sanitized_input_size": len(sanitized_data)
                }
            )
            raise HTTPException(status_code=400, detail=error_msg)
        
        # Perform async prediction with optimizations
        result = await inference_engine.predict(sanitized_data)
        
        # Calculate processing time
        processing_time = time.time() - start_time
        
        # Create response
        response = PredictionResponse(
            prediction=result["prediction"],
            confidence=result["confidence"],
            processing_time=processing_time,
            model_version=inference_engine.model_version,
            timestamp=datetime.now()
        )
        
        # Log successful prediction with comprehensive structured data
        logger.info(
            f"Prediction completed successfully",
            extra={
                "request_id": request_id,
                "client_ip": client_ip,
                "endpoint": "/predict",
                "method": "POST",
                "status_code": 200,
                "response_time": round(processing_time, 3),
                "input_size": len(prediction_request.data),
                "sanitized_input_size": len(sanitized_data),
                "prediction": result["prediction"],
                "confidence": round(result["confidence"], 3),
                "model_version": inference_engine.model_version
            }
        )
        
        return response
        
    except HTTPException as he:
        # Log HTTP exceptions (validation errors, etc.)
        processing_time = time.time() - start_time
        logger.warning(
            f"HTTP exception in prediction: {he.detail}",
            extra={
                "request_id": request_id,
                "client_ip": client_ip,
                "endpoint": "/predict",
                "method": "POST",
                "status_code": he.status_code,
                "response_time": round(processing_time, 3),
                "error_type": "HTTPException",
                "error_detail": he.detail
            }
        )
        raise
        
    except Exception as e:
        # Log unexpected errors with detailed information
        processing_time = time.time() - start_time
        error_msg = str(e)
        sanitized_error = sanitize_error_message(error_msg)
        
        logger.error(
            f"Unexpected error in prediction: {error_msg}",
            extra={
                "request_id": request_id,
                "client_ip": client_ip,
                "endpoint": "/predict",
                "method": "POST",
                "response_time": round(processing_time, 3),
                "error_type": type(e).__name__,
                "stack_trace": traceback.format_exc(),
                "original_error": error_msg,
                "sanitized_error": sanitized_error
            },
            exc_info=True
        )
        
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {sanitized_error}"
        )


@router.get("/predict/health")
@limiter.limit("60/minute")  # Rate limit: 60 requests per minute per IP
async def predict_health(request: Request) -> Dict[str, Any]:
    """Health check for prediction service with comprehensive logging"""
    request_id = getattr(request.state, 'request_id', str(uuid.uuid4()))
    client_ip = request.client.host if request.client else "unknown"
    
    try:
        # Log health check request
        logger.info(
            "Health check requested",
            extra={
                "request_id": request_id,
                "client_ip": client_ip,
                "endpoint": "/predict/health",
                "method": "GET"
            }
        )
        
        model_ready = inference_engine.health_check()
        
        health_status = {
            "status": "healthy" if model_ready else "unhealthy",
            "model_loaded": model_ready,
            "model_version": inference_engine.model_version,
            "timestamp": datetime.now().isoformat()
        }
        
        # Log health check result
        logger.info(
            f"Health check completed: {health_status['status']}",
            extra={
                "request_id": request_id,
                "client_ip": client_ip,
                "endpoint": "/predict/health",
                "method": "GET",
                "status_code": 200,
                "health_status": health_status["status"],
                "model_loaded": model_ready,
                "model_version": inference_engine.model_version
            }
        )
        
        return health_status
        
    except Exception as e:
        sanitized_error = sanitize_error_message(str(e))
        
        # Log health check failure with detailed error information
        logger.error(
            f"Health check failed: {str(e)}",
            extra={
                "request_id": request_id,
                "client_ip": client_ip,
                "endpoint": "/predict/health",
                "method": "GET",
                "error_type": type(e).__name__,
                "stack_trace": traceback.format_exc(),
                "original_error": str(e),
                "sanitized_error": sanitized_error
            },
            exc_info=True
        )
        
        return {
            "status": "unhealthy",
            "model_loaded": False,
            "error": sanitized_error,
            "timestamp": datetime.now().isoformat()
        }


@router.get("/predict/stats")
@limiter.limit("30/minute")  # Rate limit: 30 requests per minute per IP
async def predict_stats(request: Request) -> Dict[str, Any]:
    """Get performance statistics for prediction service"""
    request_id = getattr(request.state, 'request_id', str(uuid.uuid4()))
    client_ip = request.client.host if request.client else "unknown"
    
    try:
        # Log stats request
        logger.info(
            "Performance stats requested",
            extra={
                "request_id": request_id,
                "client_ip": client_ip,
                "endpoint": "/predict/stats",
                "method": "GET"
            }
        )
        
        cache_stats = inference_engine.get_cache_stats()
        circuit_breaker_stats = inference_engine.get_circuit_breaker_stats()
        
        stats = {
            "timestamp": datetime.now().isoformat(),
            "model_version": inference_engine.model_version,
            "cache": cache_stats,
            "circuit_breaker": circuit_breaker_stats,
            "service": "ai-inference-api"
        }
        
        # Log stats retrieval
        logger.info(
            "Performance stats retrieved",
            extra={
                "request_id": request_id,
                "client_ip": client_ip,
                "endpoint": "/predict/stats",
                "method": "GET",
                "status_code": 200,
                "cache_size": cache_stats["cache_size"],
                "circuit_breaker_state": circuit_breaker_stats["state"]
            }
        )
        
        return stats
        
    except Exception as e:
        sanitized_error = sanitize_error_message(str(e))
        
        # Log stats retrieval failure
        logger.error(
            f"Stats retrieval failed: {str(e)}",
            extra={
                "request_id": request_id,
                "client_ip": client_ip,
                "endpoint": "/predict/stats",
                "method": "GET",
                "error_type": type(e).__name__,
                "stack_trace": traceback.format_exc(),
                "original_error": str(e),
                "sanitized_error": sanitized_error
            },
            exc_info=True
        )
        
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve stats: {sanitized_error}"
        )


@router.post("/predict/cache/clear")
@limiter.limit("5/minute")  # Rate limit: 5 requests per minute per IP (admin operation)
async def clear_cache(request: Request) -> Dict[str, Any]:
    """Clear prediction cache (admin operation)"""
    request_id = getattr(request.state, 'request_id', str(uuid.uuid4()))
    client_ip = request.client.host if request.client else "unknown"
    
    try:
        # Log cache clear request
        logger.info(
            "Cache clear requested",
            extra={
                "request_id": request_id,
                "client_ip": client_ip,
                "endpoint": "/predict/cache/clear",
                "method": "POST"
            }
        )
        
        # Get cache size before clearing
        cache_stats_before = inference_engine.get_cache_stats()
        
        # Clear cache
        inference_engine.cache.clear()
        
        # Get cache size after clearing
        cache_stats_after = inference_engine.get_cache_stats()
        
        result = {
            "message": "Cache cleared successfully",
            "timestamp": datetime.now().isoformat(),
            "cache_size_before": cache_stats_before["cache_size"],
            "cache_size_after": cache_stats_after["cache_size"]
        }
        
        # Log cache clear completion
        logger.info(
            "Cache cleared successfully",
            extra={
                "request_id": request_id,
                "client_ip": client_ip,
                "endpoint": "/predict/cache/clear",
                "method": "POST",
                "status_code": 200,
                "cache_size_before": cache_stats_before["cache_size"],
                "cache_size_after": cache_stats_after["cache_size"]
            }
        )
        
        return result
        
    except Exception as e:
        sanitized_error = sanitize_error_message(str(e))
        
        # Log cache clear failure
        logger.error(
            f"Cache clear failed: {str(e)}",
            extra={
                "request_id": request_id,
                "client_ip": client_ip,
                "endpoint": "/predict/cache/clear",
                "method": "POST",
                "error_type": type(e).__name__,
                "stack_trace": traceback.format_exc(),
                "original_error": str(e),
                "sanitized_error": sanitized_error
            },
            exc_info=True
        )
        
        raise HTTPException(
            status_code=500,
            detail=f"Failed to clear cache: {sanitized_error}"
        )