#!/usr/bin/env python3
"""
Quick fix for camera issues - stop cameras and switch to simulation
"""

import requests
import json
import time

def stop_cameras():
    """Stop the camera system"""
    try:
        print("🛑 Stopping cameras...")
        response = requests.post(
            'http://localhost:5000/camera_control', 
            json={'action': 'stop'}, 
            timeout=10
        )
        if response.status_code == 200:
            result = response.json()
            print(f"✅ {result['message']}")
            return True
        else:
            print(f"❌ Failed to stop cameras: HTTP {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Error stopping cameras: {e}")
        return False

def disable_cameras_in_config():
    """Disable all cameras in configuration"""
    try:
        print("📝 Updating camera configuration...")
        
        # Load current config
        with open('camera_config.json', 'r') as f:
            config = json.load(f)
        
        # Disable all cameras
        for direction in ['north', 'south', 'east', 'west']:
            config['cameras'][direction]['enabled'] = False
            print(f"  Disabled {direction} camera")
        
        # Save updated config
        with open('camera_config.json', 'w') as f:
            json.dump(config, f, indent=2)
        
        print("✅ Configuration updated - all cameras disabled")
        return True
    except Exception as e:
        print(f"❌ Error updating config: {e}")
        return False

def check_system_status():
    """Check if system is running in simulation mode"""
    try:
        print("🔍 Checking system status...")
        response = requests.get('http://localhost:5000/camera_status', timeout=5)
        if response.status_code == 200:
            status = response.json()
            print(f"📷 Live cameras: {status['live_cameras']}")
            print(f"🔄 Cameras running: {status['cameras_running']}")
            return status
        else:
            print(f"❌ Failed to get status: HTTP {response.status_code}")
            return None
    except Exception as e:
        print(f"❌ Error checking status: {e}")
        return None

def main():
    print("🚦 Camera Fix Script")
    print("=" * 30)
    
    # Stop cameras
    if stop_cameras():
        time.sleep(2)  # Wait a moment
        
        # Check status
        status = check_system_status()
        if status and not status['live_cameras']:
            print("✅ System is now running in simulation mode")
            print("🎭 No more camera errors - using simulated data")
        else:
            print("⚠️ System may still be trying to use cameras")
    
    # Update configuration to prevent future issues
    disable_cameras_in_config()
    
    print("\n🎉 Fix complete!")
    print("The system should now run without camera errors.")
    print("You can access the dashboard at: http://localhost:3000")

if __name__ == "__main__":
    main()

