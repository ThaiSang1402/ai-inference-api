"""
FastAPI Application Entry Point
AI Inference API Deployment System
"""

import logging
import time
import traceback
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Dict, Any
import json
import uuid
from logging.handlers import RotatingFileHandler

from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import uvicorn

from app.api.endpoints import router as api_router

# Configure structured logging
import json
import uuid
from logging.handlers import RotatingFileHandler

class StructuredFormatter(logging.Formatter):
    """Custom formatter for structured JSON logging"""
    
    def format(self, record):
        log_entry = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "service": "ai-inference-api",
            "logger": record.name,
            "message": record.getMessage(),
        }
        
        # Add extra fields if present
        if hasattr(record, 'request_id'):
            log_entry['request_id'] = record.request_id
        if hasattr(record, 'client_ip'):
            log_entry['client_ip'] = record.client_ip
        if hasattr(record, 'endpoint'):
            log_entry['endpoint'] = record.endpoint
        if hasattr(record, 'method'):
            log_entry['method'] = record.method
        if hasattr(record, 'status_code'):
            log_entry['status_code'] = record.status_code
        if hasattr(record, 'response_time'):
            log_entry['response_time'] = record.response_time
        if hasattr(record, 'input_size'):
            log_entry['input_size'] = record.input_size
        if hasattr(record, 'prediction'):
            log_entry['prediction'] = record.prediction
        if hasattr(record, 'confidence'):
            log_entry['confidence'] = record.confidence
        if hasattr(record, 'error_type'):
            log_entry['error_type'] = record.error_type
        if hasattr(record, 'stack_trace'):
            log_entry['stack_trace'] = record.stack_trace
            
        return json.dumps(log_entry, ensure_ascii=False)

# Configure logging with structured format
structured_formatter = StructuredFormatter()

# Create rotating file handler to manage log size
file_handler = RotatingFileHandler(
    'api.log', 
    maxBytes=10*1024*1024,  # 10MB
    backupCount=5
)
file_handler.setFormatter(structured_formatter)

# Console handler with simple format for development
console_handler = logging.StreamHandler()
console_formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
console_handler.setFormatter(console_formatter)

# Configure root logger
logging.basicConfig(
    level=logging.INFO,
    handlers=[console_handler, file_handler]
)

logger = logging.getLogger(__name__)

# Global variables for application state
app_start_time = None

# Initialize rate limiter
limiter = Limiter(key_func=get_remote_address)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events with comprehensive logging"""
    global app_start_time
    
    # Startup
    app_start_time = datetime.now()
    startup_id = str(uuid.uuid4())
    
    logger.info(
        "AI Inference API starting up...",
        extra={
            "event": "startup",
            "startup_id": startup_id,
            "service": "ai-inference-api",
            "version": "1.0.0",
            "startup_time": app_start_time.isoformat()
        }
    )
    
    try:
        # Initialize components and log their status
        logger.info(
            "Initializing inference engine...",
            extra={
                "event": "component_init",
                "component": "inference_engine",
                "startup_id": startup_id
            }
        )
        
        logger.info(
            "Application initialized successfully",
            extra={
                "event": "startup_complete",
                "startup_id": startup_id,
                "service": "ai-inference-api",
                "initialization_time": (datetime.now() - app_start_time).total_seconds()
            }
        )
        
    except Exception as e:
        logger.error(
            f"Application startup failed: {str(e)}",
            extra={
                "event": "startup_failed",
                "startup_id": startup_id,
                "error_type": type(e).__name__,
                "stack_trace": traceback.format_exc()
            },
            exc_info=True
        )
        raise
    
    yield
    
    # Shutdown
    shutdown_id = str(uuid.uuid4())
    shutdown_time = datetime.now()
    total_uptime = (shutdown_time - app_start_time).total_seconds() if app_start_time else 0
    
    logger.info(
        "AI Inference API shutting down...",
        extra={
            "event": "shutdown",
            "shutdown_id": shutdown_id,
            "service": "ai-inference-api",
            "shutdown_time": shutdown_time.isoformat(),
            "total_uptime": round(total_uptime, 2)
        }
    )


# Create FastAPI application
app = FastAPI(
    title="AI Inference API",
    description="AI Inference API Deployment System for Cloud Computing Assignment",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Add rate limiter to app state
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Global exception handler for graceful error recovery
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler for graceful error recovery"""
    request_id = getattr(request.state, 'request_id', str(uuid.uuid4()))
    client_ip = request.client.host if request.client else "unknown"
    
    # Log the unhandled exception
    logger.error(
        f"Unhandled exception: {str(exc)}",
        extra={
            "request_id": request_id,
            "client_ip": client_ip,
            "endpoint": str(request.url.path),
            "method": request.method,
            "error_type": type(exc).__name__,
            "stack_trace": traceback.format_exc()
        },
        exc_info=True
    )
    
    # Sanitize error message
    def sanitize_error_message(error_msg: str) -> str:
        """Sanitize error messages to prevent information disclosure"""
        import re
        # Remove file paths
        sanitized = re.sub(r'/[^\s]*', '[path]', error_msg)
        # Remove IP addresses
        sanitized = re.sub(r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b', '[ip]', sanitized)
        return sanitized
    
    sanitized_error = sanitize_error_message(str(exc))
    
    # Return graceful error response
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "error_code": "INTERNAL_ERROR",
            "details": sanitized_error,
            "timestamp": datetime.now().isoformat(),
            "request_id": request_id
        },
        headers={
            "X-Request-ID": request_id
        }
    )

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request logging middleware with structured logging and timeout handling
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all requests and responses with comprehensive structured data and timeout handling"""
    start_time = time.time()
    request_id = str(uuid.uuid4())
    
    # Extract client information
    client_ip = request.client.host if request.client else "unknown"
    user_agent = request.headers.get("user-agent", "unknown")
    
    # Log incoming request with structured data
    logger.info(
        f"Incoming request: {request.method} {request.url.path}",
        extra={
            "request_id": request_id,
            "client_ip": client_ip,
            "endpoint": str(request.url.path),
            "method": request.method,
            "user_agent": user_agent,
            "query_params": str(request.query_params) if request.query_params else None
        }
    )
    
    # Add request ID to request state for use in endpoints
    request.state.request_id = request_id
    
    try:
        # Process request with timeout handling
        import asyncio
        
        # Set a reasonable timeout for request processing (30 seconds)
        try:
            response = await asyncio.wait_for(call_next(request), timeout=30.0)
        except asyncio.TimeoutError:
            # Handle request timeout gracefully
            process_time = time.time() - start_time
            
            logger.error(
                f"Request timeout after {process_time:.3f} seconds",
                extra={
                    "request_id": request_id,
                    "client_ip": client_ip,
                    "endpoint": str(request.url.path),
                    "method": request.method,
                    "response_time": round(process_time, 3),
                    "error_type": "TimeoutError",
                    "timeout_seconds": 30.0
                }
            )
            
            # Return timeout response
            return JSONResponse(
                status_code=504,
                content={
                    "error": "Request timeout",
                    "error_code": "TIMEOUT_ERROR",
                    "details": "Request processing exceeded maximum allowed time",
                    "timestamp": datetime.now().isoformat()
                },
                headers={
                    "X-Process-Time": str(process_time),
                    "X-Request-ID": request_id
                }
            )
        
        # Calculate processing time
        process_time = time.time() - start_time
        
        # Log successful response with structured data
        logger.info(
            f"Request completed: {response.status_code}",
            extra={
                "request_id": request_id,
                "client_ip": client_ip,
                "endpoint": str(request.url.path),
                "method": request.method,
                "status_code": response.status_code,
                "response_time": round(process_time, 3)
            }
        )
        
        # Add processing time and request ID to response headers
        response.headers["X-Process-Time"] = str(process_time)
        response.headers["X-Request-ID"] = request_id
        
        return response
        
    except Exception as e:
        # Calculate processing time for error case
        process_time = time.time() - start_time
        
        # Log error with detailed information
        logger.error(
            f"Request failed: {str(e)}",
            extra={
                "request_id": request_id,
                "client_ip": client_ip,
                "endpoint": str(request.url.path),
                "method": request.method,
                "response_time": round(process_time, 3),
                "error_type": type(e).__name__,
                "stack_trace": traceback.format_exc()
            },
            exc_info=True
        )
        
        # Re-raise the exception to be handled by FastAPI
        raise


# Include API routes
app.include_router(api_router, prefix="/api/v1", tags=["predictions"])

# Also include predict endpoint at root level for compatibility
app.include_router(api_router, tags=["predictions"])


# Health check endpoint
@app.get("/health")
@limiter.limit("60/minute")  # Rate limit: 60 requests per minute per IP
async def health_check(request: Request) -> Dict[str, Any]:
    """Health check endpoint with comprehensive logging"""
    global app_start_time
    request_id = getattr(request.state, 'request_id', str(uuid.uuid4()))
    client_ip = request.client.host if request.client else "unknown"
    
    try:
        uptime = (datetime.now() - app_start_time).total_seconds() if app_start_time else 0
        
        health_data = {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "uptime": uptime,
            "service": "ai-inference-api",
            "version": "1.0.0"
        }
        
        # Log health check with structured data
        logger.info(
            "System health check completed",
            extra={
                "request_id": request_id,
                "client_ip": client_ip,
                "endpoint": "/health",
                "method": "GET",
                "status_code": 200,
                "uptime": round(uptime, 2),
                "service_status": "healthy"
            }
        )
        
        return health_data
        
    except Exception as e:
        # Log health check failure
        logger.error(
            f"System health check failed: {str(e)}",
            extra={
                "request_id": request_id,
                "client_ip": client_ip,
                "endpoint": "/health",
                "method": "GET",
                "error_type": type(e).__name__,
                "stack_trace": traceback.format_exc()
            },
            exc_info=True
        )
        
        return {
            "status": "unhealthy",
            "timestamp": datetime.now().isoformat(),
            "error": "Health check failed",
            "service": "ai-inference-api",
            "version": "1.0.0"
        }


# Root endpoint to serve web interface
@app.get("/", response_class=HTMLResponse)
@limiter.limit("30/minute")  # Rate limit: 30 requests per minute per IP
async def read_root(request: Request):
    """Serve the web interface"""
    try:
        with open("app/static/index.html", "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    except FileNotFoundError:
        return HTMLResponse(
            content="<h1>AI Inference API</h1><p>Web interface not found. Use /docs for API documentation.</p>"
        )


# Mount static files
try:
    app.mount("/static", StaticFiles(directory="app/static"), name="static")
except RuntimeError:
    # Directory doesn't exist yet, will be created later
    logger.warning("Static directory not found, will be created later")


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )