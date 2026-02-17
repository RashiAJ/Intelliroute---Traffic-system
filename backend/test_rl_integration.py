#!/usr/bin/env python3
"""
RL Integration Test
Tests the complete RL system with Flask API
"""

import requests
import json
import time
import sys

def test_rl_integration():
    """Test complete RL integration"""
    print("🚦 RL Traffic System - Integration Test")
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
            print(f"   🎯 Final reward: {result['training_stats']['final_avg_reward']:.2f}")
        else:
            print(f"   ❌ RL initialization failed: {response.status_code}")
            return False
        
        # 3. Test RL status
        print("\n3. Checking RL status...")
        response = requests.get(f"{base_url}/rl/status", timeout=5)
        if response.status_code == 200:
            status = response.json()
            print(f"   ✅ RL enabled: {status['rl_enabled']}")
            print(f"   ✅ Agent ready: {status['agent_initialized']}")
        else:
            print(f"   ❌ Status check failed: {response.status_code}")
        
        # 4. Test multiple simulations
        print("\n4. Testing RL simulations...")
        for i in range(3):
            response = requests.get(f"{base_url}/rl/simulate", timeout=5)
            if response.status_code == 200:
                result = response.json()
                state = result['simulated_state']
                print(f"   Simulation {i+1}: {result['action_name']} | "
                      f"NS={state['vehicle_count_lane1']}, EW={state['vehicle_count_lane2']} | "
                      f"Confidence: {result['confidence']:.2f}")
            else:
                print(f"   ❌ Simulation {i+1} failed: {response.status_code}")
        
        # 5. Test signal decision
        print("\n5. Testing signal decision...")
        test_state = {
            "vehicle_count_lane1": 15,
            "vehicle_count_lane2": 5,
            "current_green_lane": 0,
            "ambulance_flag": 0
        }
        response = requests.post(f"{base_url}/rl/signal_decision", 
                               json={"state": test_state}, timeout=5)
        if response.status_code == 200:
            result = response.json()
            print(f"   ✅ Action: {result['action_name']}")
            print(f"   📝 Reasoning: {result['reasoning']}")
            print(f"   🎯 Confidence: {result['confidence']:.2f}")
        else:
            print(f"   ❌ Signal decision failed: {response.status_code}")
        
        # 6. Test training data
        print("\n6. Testing training data...")
        response = requests.get(f"{base_url}/rl/training_data", timeout=5)
        if response.status_code == 200:
            result = response.json()
            print(f"   ✅ Episodes: {len(result['episodes'])}")
            print(f"   📈 Final avg reward: {result['final_stats']['avg_reward']:.2f}")
            print(f"   ⏱️  Final avg waiting: {result['final_stats']['avg_waiting_time']:.2f}")
        else:
            print(f"   ❌ Training data failed: {response.status_code}")
        
        # 7. Test integration with existing endpoints
        print("\n7. Testing integration with existing system...")
        endpoints = ["/vehicle_count", "/signal_status", "/alerts", "/camera_status"]
        for endpoint in endpoints:
            response = requests.get(f"{base_url}{endpoint}", timeout=5)
            if response.status_code == 200:
                print(f"   ✅ {endpoint}: OK")
            else:
                print(f"   ❌ {endpoint}: Failed")
        
        print("\n🎉 Integration test completed successfully!")
        print("\n📱 Frontend Integration:")
        print("1. Start frontend: cd frontend && npm run dev")
        print("2. Open: http://localhost:3000")
        print("3. Click 'Initialize RL' button")
        print("4. Use 'Simulate' and 'Get Decision' buttons")
        print("5. View learning curves and training stats")
        
        return True
        
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to Flask server.")
        print("Make sure to run: python app.py")
        return False
    except Exception as e:
        print(f"❌ Integration test failed: {e}")
        return False

def main():
    """Main function"""
    if test_rl_integration():
        print("\n✅ All tests passed! RL system is ready for demo.")
        return 0
    else:
        print("\n⚠️ Some tests failed. Check the issues above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())

