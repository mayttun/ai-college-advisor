#!/usr/bin/env python3
"""
Test script for My New App API
"""

import requests
import json
import time
from typing import Dict, Any

API_BASE_URL = "http://localhost:8000"

def test_health_check():
    """Test the health check endpoint"""
    print("🔍 Testing health check...")
    try:
        response = requests.get(f"{API_BASE_URL}/health")
        if response.status_code == 200:
            print("✅ Health check passed")
            return True
        else:
            print(f"❌ Health check failed: {response.status_code}")
            return False
    except requests.ConnectionError:
        print("❌ Cannot connect to backend. Make sure it's running on localhost:8000")
        return False

def test_my_endpoint(data: Dict[str, Any], endpoint: str = "/my-endpoint"):
    """Test the main application endpoint"""
    print(f"🔧 Testing {endpoint} with: {data.get('param1', 'test data')}")

    try:
        response = requests.post(
            f"{API_BASE_URL}{endpoint}",
            json=data,
            headers={"Content-Type": "application/json"},
            timeout=30  # Reasonable timeout for API calls
        )

        if response.status_code == 200:
            result = response.json()
            print(f"✅ Success! Response: {result.get('result', 'Unknown')}")
            print(f"📝 Result preview: {str(result)[:100]}...")
            return True
        else:
            print(f"❌ Request failed: {response.status_code}")
            print(f"Error: {response.text}")
            return False

    except requests.Timeout:
        print("⏰ Request timed out")
        return False
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return False

def main():
    """Run all tests"""
    print("🚀 Testing My New App API\n")

    # Test health check first
    if not test_health_check():
        print("❌ Backend is not available. Please start it first.")
        return

    print()

    # Test cases
    test_cases = [
        {
            "name": "Basic Function Test",
            "data": {
                "param1": "test_value_1",
                "param2": "test_value_2"
            }
        },
        {
            "name": "Data Processing Test",
            "data": {
                "param1": "processing_data",
                "param2": "advanced_processing"
            }
        },
        {
            "name": "Error Handling Test",
            "data": {
                "param1": "error_test",
                "param2": "invalid_input"
            }
        },
        {
            "name": "Performance Test",
            "data": {
                "param1": "large_dataset",
                "param2": "performance_check"
            }
        }
    ]

    # Run tests
    for i, test_case in enumerate(test_cases):
        print(f"Test {i+1}: {test_case['name']}")
        test_my_endpoint(test_case['data'])
        print()

        if i < len(test_cases) - 1:
            print("⏳ Waiting 2 seconds before next test...\n")
            time.sleep(2)

    print("🎉 Testing completed!")

if __name__ == "__main__":
    main()
