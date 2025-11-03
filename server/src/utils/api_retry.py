"""
Enhanced API retry utilities with exponential backoff and circuit breaker pattern.
"""

import time
import random
from typing import Callable, Any, Optional, List
from core.logger import logger
import requests
from datetime import datetime, timedelta


class CircuitBreakerError(Exception):
    """Raised when circuit breaker is open."""
    pass


class APIRetryConfig:
    """Configuration for API retry behavior."""
    
    def __init__(
        self,
        max_retries: int = 3,
        base_delay: float = 1.0,
        max_delay: float = 60.0,
        exponential_base: float = 2.0,
        jitter: bool = True,
        retryable_status_codes: Optional[List[int]] = None,
        circuit_breaker_threshold: int = 5,
        circuit_breaker_timeout: int = 300  # 5 minutes
    ):
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.exponential_base = exponential_base
        self.jitter = jitter
        self.retryable_status_codes = retryable_status_codes or [500, 502, 503, 504]
        self.circuit_breaker_threshold = circuit_breaker_threshold
        self.circuit_breaker_timeout = circuit_breaker_timeout


class CircuitBreaker:
    """Simple circuit breaker implementation."""
    
    def __init__(self, threshold: int = 5, timeout: int = 300):
        self.threshold = threshold
        self.timeout = timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.state = 'CLOSED'  # CLOSED, OPEN, HALF_OPEN
    
    def call(self, func: Callable, *args, **kwargs) -> Any:
        """Call function with circuit breaker protection."""
        
        if self.state == 'OPEN':
            if self._should_attempt_reset():
                self.state = 'HALF_OPEN'
                logger.info("🔄 Circuit breaker moving to HALF_OPEN state")
            else:
                time_remaining = self.timeout - (datetime.now() - self.last_failure_time).total_seconds()
                raise CircuitBreakerError(f"Circuit breaker is OPEN. Try again in {time_remaining:.0f} seconds")
        
        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result
        except Exception as e:
            self._on_failure()
            raise
    
    def _should_attempt_reset(self) -> bool:
        """Check if enough time has passed to attempt reset."""
        if self.last_failure_time is None:
            return True
        return (datetime.now() - self.last_failure_time).total_seconds() >= self.timeout
    
    def _on_success(self):
        """Handle successful call."""
        if self.state == 'HALF_OPEN':
            logger.info("✅ Circuit breaker reset to CLOSED state")
        self.failure_count = 0
        self.state = 'CLOSED'
    
    def _on_failure(self):
        """Handle failed call."""
        self.failure_count += 1
        self.last_failure_time = datetime.now()
        
        if self.failure_count >= self.threshold:
            self.state = 'OPEN'
            logger.warning(f"🚨 Circuit breaker OPENED after {self.failure_count} failures")


class APIRetryHandler:
    """Enhanced API retry handler with exponential backoff and circuit breaker."""
    
    def __init__(self, config: APIRetryConfig = None):
        self.config = config or APIRetryConfig()
        self.circuit_breaker = CircuitBreaker(
            threshold=self.config.circuit_breaker_threshold,
            timeout=self.config.circuit_breaker_timeout
        )
    
    def retry_api_call(self, func: Callable, *args, **kwargs) -> Any:
        """
        Execute API call with retry logic and circuit breaker.
        
        Args:
            func: Function to call
            *args: Positional arguments for the function
            **kwargs: Keyword arguments for the function
            
        Returns:
            Result of the function call
            
        Raises:
            CircuitBreakerError: If circuit breaker is open
            Exception: If all retries are exhausted
        """
        
        def _execute_with_retries():
            last_exception = None
            
            for attempt in range(self.config.max_retries + 1):  # +1 for initial attempt
                try:
                    if attempt > 0:
                        delay = self._calculate_delay(attempt)
                        logger.info(f"⏱️ Retrying in {delay:.2f}s (attempt {attempt + 1}/{self.config.max_retries + 1})")
                        time.sleep(delay)
                    
                    logger.info(f"🔄 API call attempt {attempt + 1}/{self.config.max_retries + 1}")
                    result = func(*args, **kwargs)
                    
                    if attempt > 0:
                        logger.info(f"✅ API call succeeded on attempt {attempt + 1}")
                    
                    return result
                    
                except requests.exceptions.HTTPError as e:
                    last_exception = e
                    if hasattr(e, 'response') and e.response is not None:
                        status_code = e.response.status_code
                        if status_code in self.config.retryable_status_codes:
                            logger.warning(f"⚠️ Retryable HTTP error {status_code} on attempt {attempt + 1}")
                            if attempt < self.config.max_retries:
                                continue
                        else:
                            logger.error(f"❌ Non-retryable HTTP error {status_code}")
                            raise
                    else:
                        logger.error(f"❌ HTTP error without response object")
                        raise
                        
                except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as e:
                    last_exception = e
                    logger.warning(f"⚠️ Network error on attempt {attempt + 1}: {type(e).__name__}")
                    if attempt < self.config.max_retries:
                        continue
                    
                except Exception as e:
                    logger.error(f"❌ Non-retryable error: {type(e).__name__}: {str(e)}")
                    raise
            
            # All retries exhausted
            logger.error(f"❌ All {self.config.max_retries + 1} attempts failed")
            if last_exception:
                raise last_exception
            else:
                raise Exception("All retry attempts failed")
        
        # Execute with circuit breaker protection
        return self.circuit_breaker.call(_execute_with_retries)
    
    def _calculate_delay(self, attempt: int) -> float:
        """Calculate delay for exponential backoff with jitter."""
        delay = self.config.base_delay * (self.config.exponential_base ** (attempt - 1))
        delay = min(delay, self.config.max_delay)
        
        if self.config.jitter:
            # Add random jitter (±25%)
            jitter_range = delay * 0.25
            delay += random.uniform(-jitter_range, jitter_range)
            delay = max(0.1, delay)  # Ensure minimum delay
        
        return delay


# Global retry handler instances for different scenarios
TIKTOK_API_RETRY_CONFIG = APIRetryConfig(
    max_retries=4,  # 5 total attempts
    base_delay=2.0,
    max_delay=30.0,
    exponential_base=2.0,
    jitter=True,
    retryable_status_codes=[500, 502, 503, 504],
    circuit_breaker_threshold=10,  # More lenient for TikTok API
    circuit_breaker_timeout=600    # 10 minutes
)

TIKTOK_RETRY_HANDLER = APIRetryHandler(TIKTOK_API_RETRY_CONFIG)

# Specialized configuration for campaign products API (optimized for 504 timeouts)
TIKTOK_CAMPAIGN_PRODUCTS_RETRY_CONFIG = APIRetryConfig(
    max_retries=3,  # 4 total attempts (reduced to prevent API overload)
    base_delay=3.0,  # Start with 3s delay (faster recovery)
    max_delay=60.0,  # Cap at 1 minute (shorter delays)
    exponential_base=2.0,
    jitter=True,
    retryable_status_codes=[500, 502, 503, 504],
    circuit_breaker_threshold=12,  # More tolerant - allow more failures before opening
    circuit_breaker_timeout=300   # 5 minutes (shorter recovery time)
)

TIKTOK_CAMPAIGN_PRODUCTS_RETRY_HANDLER = APIRetryHandler(TIKTOK_CAMPAIGN_PRODUCTS_RETRY_CONFIG)


def retry_tiktok_api_call(func: Callable, *args, **kwargs) -> Any:
    """
    Convenience function for retrying TikTok API calls.

    Usage:
        result = retry_tiktok_api_call(partner_api.get_campaigns, campaign_type="MY_CAMPAIGNS")
    """
    return TIKTOK_RETRY_HANDLER.retry_api_call(func, *args, **kwargs)


def retry_tiktok_campaign_products_call(func: Callable, *args, **kwargs) -> Any:
    """
    Specialized retry function for TikTok campaign products API calls.
    Uses more conservative retry settings due to longer response times.

    Usage:
        result = retry_tiktok_campaign_products_call(partner_api.get_campaign_products, campaign_id="123")
    """
    return TIKTOK_CAMPAIGN_PRODUCTS_RETRY_HANDLER.retry_api_call(func, *args, **kwargs)


def get_circuit_breaker_status() -> dict:
    """Get current circuit breaker status for monitoring."""
    cb = TIKTOK_RETRY_HANDLER.circuit_breaker
    return {
        'state': cb.state,
        'failure_count': cb.failure_count,
        'last_failure_time': cb.last_failure_time.isoformat() if cb.last_failure_time else None,
        'threshold': cb.threshold,
        'timeout': cb.timeout
    }

def reset_circuit_breaker():
    """Manually reset the circuit breaker to CLOSED state."""
    cb = TIKTOK_RETRY_HANDLER.circuit_breaker
    cb.failure_count = 0
    cb.last_failure_time = None
    cb.state = 'CLOSED'
    logger.info("🔄 Circuit breaker manually reset to CLOSED state")
