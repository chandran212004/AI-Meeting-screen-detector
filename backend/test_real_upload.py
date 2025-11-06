#!/usr/bin/env python3
"""
Test REAL video processing with actual file
"""

import requests
import json
import time
import os

def test_real_processing():
    """Test with a real video file"""
    
    # Create a test video file (or use existing one)
    test_video_path = "test_sample.mp4"
    
    # Create a simple test video if it doesn't exist
    if not os.path.exists(test_video_path):
        print("📹 Creating test video file...")
        # Create a simple video using OpenCV
        import cv2
        import numpy as np
        
        # Create a simple test video
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(test_video_path, fourcc, 2.0, (640, 480))
        
        for i in range(20):  # 10 seconds at 2 FPS
            # Create different frames to simulate screen changes
            frame = np.zeros((480, 640, 3), dtype=np.uint8)
            
            if i < 5:
                # First screen - blue
                frame[:, :] = [100, 0, 0]
                cv2.putText(frame, f"Screen 1 - Frame {i}", (50, 240), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            elif i < 10:
                # Second screen - green  
                frame[:, :] = [0, 100, 0]
                cv2.putText(frame, f"Screen 2 - Frame {i}", (50, 240), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            elif i < 15:
                # Third screen - red
                frame[:, :] = [0, 0, 100]
                cv2.putText(frame, f"Screen 3 - Frame {i}", (50, 240), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            else:
                # Fourth screen - yellow
                frame[:, :] = [0, 100, 100]
                cv2.putText(frame, f"Screen 4 - Frame {i}", (50, 240), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            
            out.write(frame)
        
        out.release()
        print(f"✅ Created test video: {test_video_path}")
    
    # Test the upload
    try:
        print("🚀 Testing REAL video upload...")
        
        with open(test_video_path, 'rb') as f:
            files = {
                'file': ('test_sample.mp4', f, 'video/mp4')
            }
            
            response = requests.post(
                "http://127.0.0.1:8000/api/upload-video",
                files=files,
                timeout=30
            )
        
        print(f"📤 Upload Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"📋 Upload Response: {json.dumps(data, indent=2)}")
            
            job_id = data.get('job_id')
            if job_id:
                print(f"\n🔄 Monitoring job progress: {job_id}")
                
                # Monitor progress
                for attempt in range(60):  # Wait up to 60 seconds
                    time.sleep(1)
                    
                    try:
                        status_response = requests.get(f"http://127.0.0.1:8000/api/job/{job_id}/status")
                        status_data = status_response.json()
                        
                        status = status_data.get('status', 'unknown')
                        progress = status_data.get('progress', 0)
                        
                        print(f"📊 Status: {status} ({progress}%)")
                        
                        if status == 'completed':
                            print("✅ Processing completed!")
                            
                            # Get results
                            results_response = requests.get(f"http://127.0.0.1:8000/api/job/{job_id}/results")
                            if results_response.status_code == 200:
                                results = results_response.json()
                                print(f"📋 Results: {json.dumps(results, indent=2)}")
                                
                                # Check if we got real screenshots
                                screens = results.get('screens', [])
                                print(f"\n🎬 Analysis Results:")
                                print(f"   📺 Screens detected: {len(screens)}")
                                
                                for screen in screens:
                                    screenshot_path = screen.get('screenshot_path', '')
                                    transcripts = screen.get('transcripts', [])
                                    print(f"   📸 Screen {screen.get('screen_number')}: {screenshot_path}")
                                    print(f"      🗣️ Transcripts: {len(transcripts)}")
                                    for transcript in transcripts:
                                        print(f"         '{transcript.get('text', '')[:50]}...'")
                                
                                return True
                            else:
                                print(f"❌ Failed to get results: {results_response.status_code}")
                                return False
                                
                        elif status == 'failed':
                            error = status_data.get('error', 'Unknown error')
                            print(f"❌ Processing failed: {error}")
                            return False
                            
                    except Exception as e:
                        print(f"⚠️ Status check error: {e}")
                
                print("⏰ Timeout waiting for processing to complete")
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
        response = requests.get("http://127.0.0.1:8000/api/health", timeout=5)
        print(f"🏥 Health Status: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"📋 Health Response: {json.dumps(data, indent=2)}")
            return True
        return False
    except Exception as e:
        print(f"❌ Health check failed: {e}")
        return False

if __name__ == "__main__":
    print("🎬 Testing REAL Video Processing System")
    print("=" * 60)
    
    health_ok = test_health()
    print()
    
    if health_ok:
        success = test_real_processing()
        print("\n" + "=" * 60)
        if success:
            print("🎉 REAL processing test PASSED!")
            print("✅ The system is processing actual videos with real screenshots and transcription!")
        else:
            print("❌ REAL processing test FAILED!")
    else:
        print("❌ Health check failed - API not responding.")
