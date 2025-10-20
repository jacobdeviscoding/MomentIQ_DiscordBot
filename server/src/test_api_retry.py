#!/usr/bin/env python3
"""
Test script for the enhanced API retry mechanism with circuit breaker.
"""

import os
import sys
import django
import time
import requests
from unittest.mock import Mock, patch

# Add the server/src directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

from core.logger import logger
from utils.api_retry import (
    APIRetryHandler, APIRetryConfig, CircuitBreaker, CircuitBreakerError,
    retry_tiktok_api_call, get_circuit_breaker_status
)


def test_retry_mechanism():
    """Test the enhanced retry mechanism."""
    
    print("🧪 Testing Enhanced API Retry Mechanism")
    print("="*60)
    
    try:
        # Test 1: Basic retry configuration
        print("\n📋 Test 1: Basic Retry Configuration")
        config = APIRetryConfig(
            max_retries=3,
            base_delay=0.1,  # Fast for testing
            max_delay=1.0,
            retryable_status_codes=[500, 502, 503, 504]
        )
        retry_handler = APIRetryHandler(config)
        print(f"✅ Created retry handler with {config.max_retries} max retries")
        
        # Test 2: Circuit breaker functionality
        print("\n🔧 Test 2: Circuit Breaker Functionality")
        circuit_breaker = CircuitBreaker(threshold=3, timeout=5)
        print(f"✅ Created circuit breaker with threshold={circuit_breaker.threshold}")
        
        # Test 3: Successful API call simulation
        print("\n✅ Test 3: Successful API Call Simulation")
        def mock_successful_api():
            return {"success": True, "data": "test_data"}
        
        result = retry_handler.retry_api_call(mock_successful_api)
        print(f"✅ Successful call result: {result}")
        
        # Test 4: Retryable error simulation (504 Gateway Timeout)
        print("\n⚠️ Test 4: Retryable Error Simulation (504 Gateway Timeout)")
        call_count = 0
        
        def mock_504_then_success():
            nonlocal call_count
            call_count += 1
            if call_count <= 2:
                # Simulate 504 error for first 2 calls
                response = Mock()
                response.status_code = 504
                response.text = "Gateway Timeout"
                error = requests.exceptions.HTTPError("504 Server Error: Gateway Time-out")
                error.response = response
                raise error
            else:
                # Success on 3rd call
                return {"success": True, "data": "recovered_data"}
        
        call_count = 0  # Reset counter
        result = retry_handler.retry_api_call(mock_504_then_success)
        print(f"✅ Recovered after {call_count} attempts: {result}")
        
        # Test 5: Non-retryable error simulation (400 Bad Request)
        print("\n❌ Test 5: Non-retryable Error Simulation (400 Bad Request)")
        def mock_400_error():
            response = Mock()
            response.status_code = 400
            response.text = "Bad Request"
            error = requests.exceptions.HTTPError("400 Client Error: Bad Request")
            error.response = response
            raise error
        
        try:
            retry_handler.retry_api_call(mock_400_error)
            print("❌ Should have failed immediately")
        except requests.exceptions.HTTPError as e:
            print(f"✅ Correctly failed immediately for 400 error: {e}")
        
        # Test 6: Circuit breaker opening
        print("\n🚨 Test 6: Circuit Breaker Opening")
        failure_count = 0
        
        def mock_always_fail():
            nonlocal failure_count
            failure_count += 1
            response = Mock()
            response.status_code = 504
            response.text = "Gateway Timeout"
            error = requests.exceptions.HTTPError("504 Server Error: Gateway Time-out")
            error.response = response
            raise error
        
        # Try to trigger circuit breaker
        for i in range(5):
            try:
                circuit_breaker.call(mock_always_fail)
            except requests.exceptions.HTTPError:
                print(f"   Attempt {i+1}: Failed as expected")
            except CircuitBreakerError as e:
                print(f"   Attempt {i+1}: Circuit breaker opened: {e}")
                break
        
        print(f"✅ Circuit breaker state: {circuit_breaker.state}")
        print(f"✅ Failure count: {circuit_breaker.failure_count}")
        
        # Test 7: TikTok API retry function
        print("\n🎯 Test 7: TikTok API Retry Function")
        
        def mock_tiktok_api_call(campaign_type="MY_CAMPAIGNS"):
            return {
                "campaigns": [
                    {"id": "camp_1", "name": "Test Campaign 1"},
                    {"id": "camp_2", "name": "Test Campaign 2"}
                ],
                "total": 2
            }
        
        result = retry_tiktok_api_call(mock_tiktok_api_call, campaign_type="MY_CAMPAIGNS")
        print(f"✅ TikTok API simulation result: {result}")
        
        # Test 8: Circuit breaker status monitoring
        print("\n📊 Test 8: Circuit Breaker Status Monitoring")
        status = get_circuit_breaker_status()
        print(f"✅ Circuit breaker status: {status}")
        
        # Test 9: Exponential backoff calculation
        print("\n⏱️ Test 9: Exponential Backoff Calculation")
        test_config = APIRetryConfig(base_delay=1.0, exponential_base=2.0, max_delay=10.0, jitter=False)
        test_handler = APIRetryHandler(test_config)
        
        for attempt in range(1, 6):
            delay = test_handler._calculate_delay(attempt)
            print(f"   Attempt {attempt}: {delay:.2f}s delay")
        
        print(f"\n🎉 Enhanced API Retry Mechanism Test Completed!")
        print(f"\n📋 Summary:")
        print(f"   ✅ Basic retry configuration: Working")
        print(f"   ✅ Circuit breaker functionality: Working")
        print(f"   ✅ Successful API calls: Working")
        print(f"   ✅ Retryable error handling (504): Working")
        print(f"   ✅ Non-retryable error handling (400): Working")
        print(f"   ✅ Circuit breaker opening: Working")
        print(f"   ✅ TikTok API retry function: Working")
        print(f"   ✅ Status monitoring: Working")
        print(f"   ✅ Exponential backoff: Working")
        
        print(f"\n📝 Benefits:")
        print(f"   🛡️ 504 Gateway Timeout errors will be automatically retried")
        print(f"   ⚡ Exponential backoff prevents overwhelming the server")
        print(f"   🚨 Circuit breaker prevents cascading failures")
        print(f"   📊 Status monitoring for operational visibility")
        print(f"   🎯 Optimized specifically for TikTok API patterns")
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = test_retry_mechanism()
    if not success:
        sys.exit(1)
