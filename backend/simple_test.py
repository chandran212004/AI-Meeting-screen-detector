#!/usr/bin/env python3
"""
Simple test to verify the debug API is working.
"""

import requests
import json

def test_health():
    try:
        response = requests.get("http://localhost:8000/api/health", timeout=5)
        print(f"Health check status: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"Response: {json.dumps(data, indent=2)}")
            return True
        else:
            print(f"Error: {response.text}")
            return False
    except Exception as e:
        print(f"Health check failed: {e}")
        return False

def test_root():
    try:
        response = requests.get("http://localhost:8000/", timeout=5)
        print(f"Root endpoint status: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"Response: {json.dumps(data, indent=2)}")
            return True
        else:
            print(f"Error: {response.text}")
            return False
    except Exception as e:
        print(f"Root endpoint failed: {e}")
        return False

if __name__ == "__main__":
    print("Testing dependencies...")
    print("=" * 40)
    
    try:
        import torch
        print(f"✅ PyTorch imported: {torch.__version__}")
        
        print("Testing Whisper import...")
        import whisper
        print("✅ Whisper imported successfully")
        
        print("Testing OpenCV import...")
        import cv2
        print(f"✅ OpenCV imported: {cv2.__version__}")
        
        print("Testing FastAPI import...")
        import fastapi
        print(f"✅ FastAPI imported: {fastapi.__version__}")
        
        print("\n🎯 All imports successful! Ready to start backend.")
        
    except Exception as e:
        print(f"❌ Import failed: {e}")
        print("Need to fix dependencies before starting backend.")
        
    print("\nTesting Debug API...")
    print("=" * 40)
    
    health_ok = test_health()
    print()
    root_ok = test_root()
    
    print("\n" + "=" * 40)
    if health_ok and root_ok:
        print("✅ API is working correctly!")
    else:
        print("❌ API has issues")
