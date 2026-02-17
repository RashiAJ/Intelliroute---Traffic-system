#!/usr/bin/env python3
"""
Test available cameras on the system
"""

import cv2

def test_cameras():
    print("🔍 Testing available cameras...")
    print("=" * 40)
    
    available_cameras = []
    
    # Test camera indices 0-9
    for i in range(10):
        print(f"Testing camera {i}...", end=" ")
        cap = cv2.VideoCapture(i)
        
        if cap.isOpened():
            ret, frame = cap.read()
            if ret and frame is not None:
                print("✅ Working")
                available_cameras.append(i)
                # Get camera info
                width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                fps = cap.get(cv2.CAP_PROP_FPS)
                print(f"    Resolution: {width}x{height}, FPS: {fps}")
            else:
                print("❌ Opens but no frame")
        else:
            print("❌ Not accessible")
        
        cap.release()
    
    print("\n" + "=" * 40)
    if available_cameras:
        print(f"✅ Found {len(available_cameras)} working camera(s): {available_cameras}")
        print("\nTo use these cameras, update camera_config.json:")
        for i, cam_id in enumerate(available_cameras[:4]):  # Max 4 cameras
            direction = ["north", "south", "east", "west"][i]
            print(f'  "{direction}": {{"source": {cam_id}, "enabled": true}}')
    else:
        print("❌ No cameras found!")
        print("\nPossible solutions:")
        print("1. Check if camera is connected")
        print("2. Install camera drivers")
        print("3. Check if camera is being used by another app")
        print("4. Try running as administrator")
        print("5. Use video files instead of cameras")
    
    return available_cameras

if __name__ == "__main__":
    test_cameras()

