#!/usr/bin/env python3
"""
Simple test script to check if the video feed endpoint is working
"""

import requests
import time

def test_video_feed():
    """Test the video feed endpoint"""
    try:
        print("Testing video feed endpoint...")
        response = requests.get("http://localhost:5000/video_feed", stream=True, timeout=5)
        
        print(f"Status Code: {response.status_code}")
        print(f"Content-Type: {response.headers.get('Content-Type', 'Not set')}")
        print(f"Response Headers: {dict(response.headers)}")
        
        if response.status_code == 200:
            print("✅ Video feed endpoint is responding!")
            
            # Try to read a few chunks
            chunk_count = 0
            for chunk in response.iter_content(chunk_size=1024):
                chunk_count += 1
                print(f"Received chunk {chunk_count}, size: {len(chunk)} bytes")
                if chunk_count >= 3:  # Just test first 3 chunks
                    break
                    
            print("✅ Video feed is streaming data!")
        else:
            print(f"❌ Video feed endpoint returned status {response.status_code}")
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Error connecting to video feed: {e}")
    except Exception as e:
        print(f"❌ Unexpected error: {e}")

if __name__ == "__main__":
    test_video_feed()

