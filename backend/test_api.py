#!/usr/bin/env python3
"""
Simple test script to verify the API is working correctly.
Run this after starting the backend services.
"""

import requests
import time
import json

BASE_URL = "http://localhost:8000"

def test_health_check():
    """Test the health check endpoint."""
    print("Testing health check...")
    try:
        response = requests.get(f"{BASE_URL}/api/health")
        if response.status_code == 200:
            print("✓ Health check passed")
            return True
        else:
            print(f"✗ Health check failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ Health check error: {e}")
        return False

def test_root_endpoint():
    """Test the root endpoint."""
    print("Testing root endpoint...")
    try:
        response = requests.get(f"{BASE_URL}/")
        if response.status_code == 200:
            data = response.json()
            print(f"✓ Root endpoint: {data.get('message', 'OK')}")
            return True
        else:
            print(f"✗ Root endpoint failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ Root endpoint error: {e}")
        return False

def test_invalid_job_status():
    """Test job status with invalid job ID."""
    print("Testing invalid job status...")
    try:
        response = requests.get(f"{BASE_URL}/api/job/invalid-job-id/status")
        if response.status_code == 404:
            print("✓ Invalid job ID correctly returns 404")
            return True
        else:
            print(f"✗ Expected 404, got: {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ Invalid job test error: {e}")
        return False

def main():
    """Run all tests."""
    print("Video Analysis API Test Suite")
    print("=" * 40)
    
    tests = [
        test_health_check,
        test_root_endpoint,
        test_invalid_job_status,
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
        print()
    
    print("=" * 40)
    print(f"Tests passed: {passed}/{total}")
    
    if passed == total:
        print("🎉 All tests passed! API is working correctly.")
    else:
        print("⚠️  Some tests failed. Check the backend services.")
    
    print("\nTo test video upload:")
    print("1. Open http://localhost:3000 in your browser")
    print("2. Upload a test video file")
    print("3. Monitor the processing status")

if __name__ == "__main__":
    main()
