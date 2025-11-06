#!/usr/bin/env python3
"""
Test the complete upload workflow
"""

import requests
import json
import io

def test_upload():
    """Test file upload endpoint"""
    
    # Create a fake video file for testing
    fake_video_content = b"fake video content for testing" * 1000  # Make it bigger
    
    files = {
        'file': ('test_video.mp4', io.BytesIO(fake_video_content), 'video/mp4')
    }
    
    try:
        print("Testing file upload...")
        response = requests.post(
            "http://127.0.0.1:8000/api/upload-video",
            files=files,
            timeout=10
        )
        
        print(f"Upload Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"Upload Response: {json.dumps(data, indent=2)}")
            
            job_id = data.get('job_id')
            if job_id:
                # Test status endpoint
                print(f"\nTesting status for job: {job_id}")
                status_response = requests.get(f"http://127.0.0.1:8000/api/job/{job_id}/status")
                print(f"Status: {status_response.json()}")
                
                # Test results endpoint
                print(f"\nTesting results for job: {job_id}")
                results_response = requests.get(f"http://127.0.0.1:8000/api/job/{job_id}/results")
                print(f"Results: {json.dumps(results_response.json(), indent=2)}")
                
                return True
        else:
            print(f"Upload failed: {response.text}")
            return False
            
    except Exception as e:
        print(f"Upload test failed: {e}")
        return False

def test_health():
    """Test health endpoint"""
    try:
        response = requests.get("http://127.0.0.1:8000/api/health", timeout=3)
        print(f"Health Status: {response.status_code}")
        print(f"Health Response: {response.json()}")
        return response.status_code == 200
    except Exception as e:
        print(f"Health test failed: {e}")
        return False

if __name__ == "__main__":
    print("Testing Video Analysis Debug API")
    print("=" * 50)
    
    health_ok = test_health()
    print()
    
    if health_ok:
        upload_ok = test_upload()
        print("\n" + "=" * 50)
        if upload_ok:
            print("✅ All tests passed! API is working correctly.")
        else:
            print("❌ Upload test failed.")
    else:
        print("❌ Health check failed - API not responding.")
