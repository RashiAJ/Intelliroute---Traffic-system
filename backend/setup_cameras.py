#!/usr/bin/env python3
"""
Camera Setup and Configuration Script
Helps configure cameras for the traffic management system
"""

import cv2
import json
import os
import sys
from camera_manager import CameraManager

def test_camera_sources():
    """Test available camera sources"""
    print("🔍 Testing available camera sources...")
    available_cameras = []
    
    # Test common camera indices
    for i in range(10):
        cap = cv2.VideoCapture(i)
        if cap.isOpened():
            ret, frame = cap.read()
            if ret and frame is not None:
                available_cameras.append(i)
                print(f"✅ Camera {i}: Available")
            else:
                print(f"❌ Camera {i}: Opened but no frame")
            cap.release()
        else:
            print(f"❌ Camera {i}: Not accessible")
    
    return available_cameras

def interactive_camera_setup():
    """Interactive camera configuration"""
    print("\n🎥 Interactive Camera Setup")
    print("=" * 50)
    
    # Test available cameras
    available = test_camera_sources()
    
    if not available:
        print("\n⚠️ No cameras detected!")
        print("Make sure your cameras are connected and drivers are installed.")
        return None
    
    print(f"\n📷 Found {len(available)} available camera(s): {available}")
    
    # Create configuration
    config = {
        "cameras": {},
        "detection": {
            "confidence": 0.4,
            "update_interval": 1.0,
            "show_debug": False,
            "vehicle_classes": ["car", "motorcycle", "bus", "truck"]
        },
        "system": {
            "auto_start": True,
            "fallback_to_simulation": True,
            "max_retry_attempts": 3
        }
    }
    
    directions = ["north", "south", "east", "west"]
    
    for direction in directions:
        print(f"\n📍 Setting up {direction.upper()} camera:")
        
        # Select camera source
        if len(available) == 1:
            source = available[0]
            print(f"Using only available camera: {source}")
        else:
            print(f"Available cameras: {available}")
            while True:
                try:
                    source = int(input(f"Enter camera index for {direction} (0-9): "))
                    if source in available:
                        break
                    else:
                        print(f"Camera {source} not available. Try: {available}")
                except ValueError:
                    print("Please enter a valid number")
        
        # Enable/disable camera
        enable = input(f"Enable {direction} camera? (y/n): ").lower().startswith('y')
        
        # Default ROI (can be customized later)
        roi = {
            "north": [[100, 50], [300, 50], [300, 200], [100, 200]],
            "south": [[100, 300], [300, 300], [300, 450], [100, 450]],
            "east": [[300, 100], [500, 100], [500, 300], [300, 300]],
            "west": [[50, 100], [200, 100], [200, 300], [50, 300]]
        }
        
        config["cameras"][direction] = {
            "source": source,
            "roi": roi[direction],
            "enabled": enable,
            "description": f"{direction.title()}bound traffic camera"
        }
        
        print(f"✅ {direction} camera configured")
    
    return config

def save_configuration(config):
    """Save configuration to file"""
    config_file = "camera_config.json"
    try:
        with open(config_file, 'w') as f:
            json.dump(config, f, indent=2)
        print(f"\n💾 Configuration saved to {config_file}")
        return True
    except Exception as e:
        print(f"❌ Error saving configuration: {e}")
        return False

def test_configuration():
    """Test the saved configuration"""
    print("\n🧪 Testing configuration...")
    
    try:
        camera_manager = CameraManager()
        
        # Test each camera
        for direction in ["north", "south", "east", "west"]:
            if camera_manager.config["cameras"][direction]["enabled"]:
                print(f"Testing {direction} camera...", end=" ")
                if camera_manager.test_camera(direction):
                    print("✅ Working")
                else:
                    print("❌ Not working")
            else:
                print(f"{direction} camera: Disabled")
        
        return True
    except Exception as e:
        print(f"❌ Configuration test failed: {e}")
        return False

def main():
    """Main setup function"""
    print("🚦 Traffic Management System - Camera Setup")
    print("=" * 50)
    
    # Check if config already exists
    if os.path.exists("camera_config.json"):
        print("📁 Existing configuration found.")
        choice = input("Do you want to reconfigure? (y/n): ").lower()
        if not choice.startswith('y'):
            print("Using existing configuration.")
            test_configuration()
            return
    
    # Interactive setup
    config = interactive_camera_setup()
    
    if config is None:
        print("❌ Setup cancelled or failed")
        return
    
    # Save configuration
    if save_configuration(config):
        print("\n🎉 Camera setup completed successfully!")
        
        # Test configuration
        if test_configuration():
            print("\n✅ All cameras are working correctly!")
            print("\n🚀 You can now start the traffic management system:")
            print("   python app.py")
        else:
            print("\n⚠️ Some cameras may not be working correctly.")
            print("You can still run the system with simulation mode.")
    else:
        print("❌ Setup failed")

if __name__ == "__main__":
    main()
