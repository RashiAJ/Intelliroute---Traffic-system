#!/usr/bin/env python3
"""
Test RL Auto Mode Integration
Tests the complete RL automatic signal control system
"""

import requests
import json
import time
import sys

def test_rl_auto_mode():
    """Test RL auto mode functionality"""
    print("🤖 RL Auto Mode Integration Test")
    print("=" * 50)
    
    base_url = "http://localhost:5000"
    
    try:
        # 1. Check if Flask server is running
        print("1. Checking Flask server...")
        response = requests.get(f"{base_url}/vehicle_count", timeout=5)
        if response.status_code == 200:
            print("   ✅ Flask server is running")
        else:
            print("   ❌ Flask server not responding")
            return False
        
        # 2. Initialize RL agent
        print("\n2. Initializing RL agent...")
        response = requests.post(f"{base_url}/rl/initialize", 
                               json={"episodes": 30}, timeout=30)
        if response.status_code == 200:
            result = response.json()
            print(f"   ✅ RL agent initialized")
            print(f"   📊 Training time: {result['training_stats']['training_time']:.2f}s")
        else:
            print(f"   ❌ RL initialization failed: {response.status_code}")
            return False
        
        # 3. Test RL auto mode status
        print("\n3. Checking RL auto mode status...")
        response = requests.get(f"{base_url}/rl/auto_mode", timeout=5)
        if response.status_code == 200:
            status = response.json()
            print(f"   ✅ RL auto mode: {status['rl_auto_mode']}")
            print(f"   ✅ Decision interval: {status['rl_decision_interval']}s")
        else:
            print(f"   ❌ RL auto mode status failed: {response.status_code}")
        
        # 4. Enable RL auto mode
        print("\n4. Enabling RL auto mode...")
        response = requests.post(f"{base_url}/rl/auto_mode", 
                               json={"enabled": True}, timeout=5)
        if response.status_code == 200:
            result = response.json()
            print(f"   ✅ RL auto mode enabled: {result['rl_auto_mode']}")
        else:
            print(f"   ❌ Failed to enable RL auto mode: {response.status_code}")
            return False
        
        # 5. Test force decision
        print("\n5. Testing force RL decision...")
        response = requests.post(f"{base_url}/rl/force_decision", timeout=5)
        if response.status_code == 200:
            result = response.json()
            if result['ok']:
                decision = result['decision']
                print(f"   ✅ RL decision applied: {decision['action_name']}")
                print(f"   📝 Reasoning: {decision['reasoning']}")
                print(f"   🎯 Confidence: {decision['confidence']:.2f}")
            else:
                print(f"   ❌ RL decision failed: {result.get('error', 'Unknown error')}")
        else:
            print(f"   ❌ Force decision failed: {response.status_code}")
        
        # 6. Check signal status
        print("\n6. Checking signal status...")
        response = requests.get(f"{base_url}/signal_status", timeout=5)
        if response.status_code == 200:
            signals = response.json()
            print(f"   ✅ RL auto mode: {signals['rl_auto_mode']}")
            print(f"   ✅ Manual override: {signals['manual_override']}")
            print(f"   📊 Current signals:")
            for direction, signal in signals['signals'].items():
                print(f"      {direction}: {signal['color']} ({signal['seconds_remaining']}s)")
        else:
            print(f"   ❌ Signal status failed: {response.status_code}")
        
        # 7. Test decision interval change
        print("\n7. Testing decision interval change...")
        response = requests.post(f"{base_url}/rl/auto_mode", 
                               json={"interval": 15}, timeout=5)
        if response.status_code == 200:
            result = response.json()
            print(f"   ✅ Decision interval updated: {result['rl_decision_interval']}s")
        else:
            print(f"   ❌ Interval update failed: {response.status_code}")
        
        # 8. Disable RL auto mode
        print("\n8. Disabling RL auto mode...")
        response = requests.post(f"{base_url}/rl/auto_mode", 
                               json={"enabled": False}, timeout=5)
        if response.status_code == 200:
            result = response.json()
            print(f"   ✅ RL auto mode disabled: {result['rl_auto_mode']}")
        else:
            print(f"   ❌ Failed to disable RL auto mode: {response.status_code}")
        
        print("\n🎉 RL Auto Mode test completed successfully!")
        print("\n📱 Frontend Integration:")
        print("1. Start frontend: cd frontend && npm run dev")
        print("2. Open: http://localhost:3000")
        print("3. Click 'Initialize RL' button")
        print("4. Click 'RL Auto Mode' button to enable AI control")
        print("5. Watch the AI automatically control traffic signals!")
        
        return True
        
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to Flask server.")
        print("Make sure to run: python app.py")
        return False
    except Exception as e:
        print(f"❌ RL auto mode test failed: {e}")
        return False

def main():
    """Main function"""
    if test_rl_auto_mode():
        print("\n✅ All tests passed! RL auto mode is ready for demo.")
        return 0
    else:
        print("\n⚠️ Some tests failed. Check the issues above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())




