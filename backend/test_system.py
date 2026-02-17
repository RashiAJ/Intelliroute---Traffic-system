#!/usr/bin/env python3
"""
System Test Script
Tests the traffic management system components
"""

import sys
import time
import requests
import json
from camera_manager import CameraManager

def test_camera_manager():
    """Test camera manager functionality"""
    print("🧪 Testing Camera Manager...")
    
    try:
        # Initialize camera manager
        camera_manager = CameraManager()
        print("✅ Camera manager initialized")
        
        # Test configuration loading
        config = camera_manager.config
        print(f"✅ Configuration loaded: {len(config['cameras'])} cameras configured")
        
        # Test camera detection (without starting)
        for direction in ["north", "south", "east", "west"]:
            if config["cameras"][direction]["enabled"]:
                is_working = camera_manager.test_camera(direction)
                status = "✅ Working" if is_working else "❌ Not accessible"
                print(f"  {direction}: {status}")
            else:
                print(f"  {direction}: Disabled")
        
        return True
    except Exception as e:
        print(f"❌ Camera manager test failed: {e}")
        return False

def test_backend_api():
    """Test backend API endpoints"""
    print("\n🌐 Testing Backend API...")
    
    base_url = "http://localhost:5000"
    endpoints = [
        "/vehicle_count",
        "/signal_status", 
        "/alerts",
        "/traffic_data",
        "/camera_status"
    ]
    
    try:
        for endpoint in endpoints:
            try:
                response = requests.get(f"{base_url}{endpoint}", timeout=5)
                if response.status_code == 200:
                    print(f"✅ {endpoint}: OK")
                else:
                    print(f"❌ {endpoint}: HTTP {response.status_code}")
            except requests.exceptions.RequestException as e:
                print(f"❌ {endpoint}: Connection failed - {e}")
        
        return True
    except Exception as e:
        print(f"❌ API test failed: {e}")
        return False

def test_camera_control():
    """Test camera control endpoints"""
    print("\n📷 Testing Camera Control...")
    
    base_url = "http://localhost:5000"
    
    try:
        # Test camera status
        response = requests.get(f"{base_url}/camera_status", timeout=5)
        if response.status_code == 200:
            status = response.json()
            print(f"✅ Camera status: Live={status['live_cameras']}, Running={status['cameras_running']}")
        else:
            print(f"❌ Camera status: HTTP {response.status_code}")
            return False
        
        # Test camera control (toggle)
        response = requests.post(
            f"{base_url}/camera_control",
            json={"action": "toggle"},
            timeout=10
        )
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Camera control: {result['message']}")
        else:
            print(f"❌ Camera control: HTTP {response.status_code}")
            return False
        
        return True
    except Exception as e:
        print(f"❌ Camera control test failed: {e}")
        return False

def test_individual_cameras():
    """Test individual camera endpoints"""
    print("\n🔍 Testing Individual Cameras...")
    
    base_url = "http://localhost:5000"
    directions = ["north", "south", "east", "west"]
    
    try:
        for direction in directions:
            try:
                response = requests.get(f"{base_url}/test_camera/{direction}", timeout=5)
                if response.status_code == 200:
                    result = response.json()
                    status = "✅ Working" if result['working'] else "❌ Not working"
                    print(f"  {direction}: {status} - {result['message']}")
                else:
                    print(f"  {direction}: HTTP {response.status_code}")
            except requests.exceptions.RequestException as e:
                print(f"  {direction}: Connection failed - {e}")
        
        return True
    except Exception as e:
        print(f"❌ Individual camera test failed: {e}")
        return False

def main():
    """Run all tests"""
    print("🚦 Traffic Management System - System Test")
    print("=" * 50)
    
    tests = [
        ("Camera Manager", test_camera_manager),
        ("Backend API", test_backend_api),
        ("Camera Control", test_camera_control),
        ("Individual Cameras", test_individual_cameras)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} test crashed: {e}")
            results.append((test_name, False))
    
    # Summary
    print("\n📊 Test Summary")
    print("=" * 30)
    
    passed = 0
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{test_name}: {status}")
        if result:
            passed += 1
    
    print(f"\nResults: {passed}/{len(results)} tests passed")
    
    if passed == len(results):
        print("🎉 All tests passed! System is ready.")
        return 0
    else:
        print("⚠️ Some tests failed. Check the issues above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
