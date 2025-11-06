#!/usr/bin/env python3
"""
Test with real video file
"""

import requests
import json
import time
import os

def test_real_video_upload():
    """Test upload with real video file"""
    
    video_file = "test_sample.mp4"
    
    if not os.path.exists(video_file):
        print(f"❌ Video file {video_file} not found")
        return False
    
    print(f"📹 Testing upload with real video: {video_file}")
    print(f"📏 File size: {os.path.getsize(video_file)} bytes")
    
    try:
        with open(video_file, 'rb') as f:
            files = {
                'file': (video_file, f, 'video/mp4')
            }
            
            print("🚀 Starting upload...")
            response = requests.post(
                "http://127.0.0.1:8000/api/upload-video",
                files=files,
                timeout=120  # 2 minutes timeout for processing
            )
            
            print(f"📤 Upload Status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Upload Response: {json.dumps(data, indent=2)}")
                
                job_id = data.get('job_id')
                if job_id:
                    # Test status endpoint
                    print(f"\n📊 Checking status for job: {job_id}")
                    status_response = requests.get(f"http://127.0.0.1:8000/api/job/{job_id}/status")
                    print(f"Status: {status_response.json()}")
                    
                    # Test results endpoint
                    print(f"\n📋 Checking results for job: {job_id}")
                    results_response = requests.get(f"http://127.0.0.1:8000/api/job/{job_id}/results")
                    
                    if results_response.status_code == 200:
                        results = results_response.json()
                        print(f"✅ Results received!")
                        print(f"📸 Screens detected: {len(results.get('screens', []))}")
                        
                        # Show first screen details
                        screens = results.get('screens', [])
                        if screens:
                            first_screen = screens[0]
                            print(f"\n🖼️ First screen details:")
                            print(f"   Timestamp: {first_screen.get('timestamp')}s")
                            print(f"   Screenshot: {first_screen.get('screenshot_path')}")
                            print(f"   Transcripts: {len(first_screen.get('transcripts', []))}")
                            
                            if first_screen.get('transcripts'):
                                first_transcript = first_screen['transcripts'][0]
                                print(f"   First transcript: '{first_transcript.get('text', '')[:50]}...'")
                        
                        return True
                    else:
                        print(f"❌ Results error: {results_response.text}")
                        return False
                        
            else:
                print(f"❌ Upload failed: {response.text}")
                return False
                
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False

def test_health():
    """Test health endpoint"""
    try:
        response = requests.get("http://127.0.0.1:8000/api/health", timeout=3)
        print(f"💚 Health Status: {response.status_code}")
        return response.status_code == 200
    except Exception as e:
        print(f"❌ Health test failed: {e}")
        return False

if __name__ == "__main__":
    print("🧪 Testing Video Analysis with Real Video")
    print("=" * 60)
    
    health_ok = test_health()
    print()
    
    if health_ok:
        upload_ok = test_real_video_upload()
        print("\n" + "=" * 60)
        if upload_ok:
            print("🎉 SUCCESS! Video analysis system is working perfectly!")
            print("🌐 You can now test uploads through the web interface.")
        else:
            print("❌ Video processing failed.")
    else:
        print("❌ Health check failed - API not responding.")
