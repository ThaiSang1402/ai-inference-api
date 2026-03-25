"""
Pydantic Models for Request/Response Validation
AI Inference API Deployment System
"""

import asyncio
import time
from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field, field_validator


class PredictionRequest(BaseModel):
    """Request model for prediction endpoint"""
    data: str = Field(..., min_length=1, max_length=10000, description="Input text for prediction")
    options: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional options")
    
    @field_validator('data')
    @classmethod
    def validate_data(cls, v):
        """Validate input data"""
        if not v or not v.strip():
            raise ValueError("Input data cannot be empty or whitespace only")
        return v.strip()


class PredictionResponse(BaseModel):
    """Response model for prediction endpoint"""
    prediction: str = Field(..., description="Model prediction result")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score between 0 and 1")
    processing_time: float = Field(..., ge=0.0, description="Processing time in seconds")
    model_version: str = Field(default="1.0", description="Model version identifier")
    timestamp: datetime = Field(default_factory=datetime.now, description="Response timestamp")
    
    model_config = {"protected_namespaces": ()}


class HealthResponse(BaseModel):
    """Response model for health check endpoint"""
    status: str = Field(..., description="Service status")
    timestamp: datetime = Field(..., description="Current timestamp")
    uptime: float = Field(..., ge=0.0, description="Service uptime in seconds")
    service: str = Field(..., description="Service name")
    version: str = Field(..., description="Service version")


class ErrorResponse(BaseModel):
    """Response model for error cases"""
    error: str = Field(..., description="Error message")
    error_code: str = Field(..., description="Error code identifier")
    details: Optional[str] = Field(None, description="Additional error details")
    timestamp: datetime = Field(default_factory=datetime.now, description="Error timestamp")


class CircuitBreakerState(BaseModel):
    """Circuit breaker state model"""
    state: str = Field(..., description="Circuit breaker state: CLOSED, OPEN, HALF_OPEN")
    failure_count: int = Field(default=0, description="Current failure count")
    last_failure_time: Optional[datetime] = Field(None, description="Last failure timestamp")
    success_count: int = Field(default=0, description="Success count in HALF_OPEN state")


class ModelCache:
    """Simple in-memory cache for model predictions"""
    
    def __init__(self, max_size: int = 1000, ttl_seconds: int = 300):
        self.cache: Dict[str, Dict[str, Any]] = {}
        self.max_size = max_size
        self.ttl_seconds = ttl_seconds
    
    def get(self, key: str) -> Optional[Dict[str, Any]]:
        """Get cached prediction if valid"""
        if key in self.cache:
            entry = self.cache[key]
            if time.time() - entry["timestamp"] < self.ttl_seconds:
                return entry["result"]
            else:
                # Remove expired entry
                del self.cache[key]
        return None
    
    def set(self, key: str, result: Dict[str, Any]) -> None:
        """Cache prediction result"""
        # Implement simple LRU by removing oldest entries when at capacity
        if len(self.cache) >= self.max_size:
            oldest_key = min(self.cache.keys(), key=lambda k: self.cache[k]["timestamp"])
            del self.cache[oldest_key]
        
        self.cache[key] = {
            "result": result,
            "timestamp": time.time()
        }
    
    def clear(self) -> None:
        """Clear all cached entries"""
        self.cache.clear()


class CircuitBreaker:
    """Circuit breaker pattern implementation for fault tolerance"""
    
    def __init__(self, failure_threshold: int = 5, timeout_seconds: int = 60, success_threshold: int = 3):
        self.failure_threshold = failure_threshold
        self.timeout_seconds = timeout_seconds
        self.success_threshold = success_threshold
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time: Optional[datetime] = None
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN
    
    def can_execute(self) -> bool:
        """Check if operation can be executed based on circuit breaker state"""
        if self.state == "CLOSED":
            return True
        elif self.state == "OPEN":
            if self.last_failure_time and (
                datetime.now() - self.last_failure_time
            ).total_seconds() > self.timeout_seconds:
                self.state = "HALF_OPEN"
                self.success_count = 0
                return True
            return False
        elif self.state == "HALF_OPEN":
            return True
        return False
    
    def record_success(self) -> None:
        """Record successful operation"""
        if self.state == "HALF_OPEN":
            self.success_count += 1
            if self.success_count >= self.success_threshold:
                self.state = "CLOSED"
                self.failure_count = 0
        elif self.state == "CLOSED":
            self.failure_count = 0
    
    def record_failure(self) -> None:
        """Record failed operation"""
        self.failure_count += 1
        self.last_failure_time = datetime.now()
        
        if self.state == "CLOSED" and self.failure_count >= self.failure_threshold:
            self.state = "OPEN"
        elif self.state == "HALF_OPEN":
            self.state = "OPEN"
            self.success_count = 0
    
    def get_state(self) -> CircuitBreakerState:
        """Get current circuit breaker state"""
        return CircuitBreakerState(
            state=self.state,
            failure_count=self.failure_count,
            last_failure_time=self.last_failure_time,
            success_count=self.success_count
        )


async def retry_with_exponential_backoff(
    func,
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    backoff_factor: float = 2.0
):
    """
    Retry function with exponential backoff
    
    Args:
        func: Async function to retry
        max_retries: Maximum number of retry attempts
        base_delay: Initial delay in seconds
        max_delay: Maximum delay in seconds
        backoff_factor: Multiplier for delay on each retry
    
    Returns:
        Result of successful function call
    
    Raises:
        Last exception if all retries fail
    """
    last_exception = None
    
    for attempt in range(max_retries + 1):  # +1 for initial attempt
        try:
            if asyncio.iscoroutinefunction(func):
                return await func()
            else:
                return func()
        except Exception as e:
            last_exception = e
            
            if attempt == max_retries:
                # Last attempt failed, raise the exception
                raise e
            
            # Calculate delay with exponential backoff
            delay = min(base_delay * (backoff_factor ** attempt), max_delay)
            await asyncio.sleep(delay)
    
    # This should never be reached, but just in case
    if last_exception:
        raise last_exception