#!/usr/bin/env python3
"""
RL Traffic Signal Optimization Demo
Quick training and testing script for hackathon demo
"""

import requests
import json
import time
import sys
from rl_q_learning import QLearningAgent
from rl_traffic_environment import TrafficEnvironment

def train_and_save_model():
    """Train RL agent and save model"""
    print("🤖 Training RL Traffic Signal Agent...")
    print("=" * 50)
    
    # Create and train agent
    agent = QLearningAgent(learning_rate=0.2, epsilon=0.3)
    training_stats = agent.train(num_episodes=100, verbose=True)
    
    # Save model
    agent.save_model("rl_traffic_model.json")
    print(f"\n💾 Model saved to rl_traffic_model.json")
    
    return agent, training_stats

def test_agent(agent):
    """Test trained agent with sample scenarios"""
    print("\n🧪 Testing Trained Agent...")
    print("=" * 30)
    
    env = TrafficEnvironment()
    
    # Test scenarios
    test_scenarios = [
        {"name": "Heavy NS traffic", "lane1": 15, "lane2": 3, "green": 0, "ambulance": 0},
        {"name": "Heavy EW traffic", "lane1": 2, "lane2": 18, "green": 1, "ambulance": 0},
        {"name": "Ambulance emergency", "lane1": 8, "lane2": 12, "green": 0, "ambulance": 1},
        {"name": "Balanced traffic", "lane1": 10, "lane2": 9, "green": 1, "ambulance": 0}
    ]
    
    for scenario in test_scenarios:
        print(f"\n📋 Scenario: {scenario['name']}")
        
        # Set environment state
        env.vehicle_count_lane1 = scenario["lane1"]
        env.vehicle_count_lane2 = scenario["lane2"]
        env.current_green_lane = scenario["green"]
        env.ambulance_flag = scenario["ambulance"]
        
        # Get agent recommendation
        state = env._get_state()
        action_info = agent.get_best_action(state)
        
        print(f"   State: NS={scenario['lane1']}, EW={scenario['lane2']}, "
              f"Green={'NS' if scenario['green']==0 else 'EW'}, "
              f"Ambulance={'Yes' if scenario['ambulance'] else 'No'}")
        print(f"   Action: {action_info['action_name']} (confidence: {action_info['confidence']:.2f})")
        print(f"   Q-values: {[f'{q:.2f}' for q in action_info['q_values']]}")

def demo_api_calls():
    """Demo API calls to Flask server"""
    print("\n🌐 Testing Flask API Endpoints...")
    print("=" * 40)
    
    base_url = "http://localhost:5000"
    
    try:
        # Test RL status
        print("1. Checking RL status...")
        response = requests.get(f"{base_url}/rl/status", timeout=5)
        if response.status_code == 200:
            status = response.json()
            print(f"   ✅ RL enabled: {status['rl_enabled']}")
            print(f"   ✅ Agent initialized: {status['agent_initialized']}")
        else:
            print(f"   ❌ Status check failed: {response.status_code}")
            return False
        
        # Initialize RL agent
        print("\n2. Initializing RL agent...")
        response = requests.post(f"{base_url}/rl/initialize", 
                               json={"episodes": 50}, timeout=30)
        if response.status_code == 200:
            result = response.json()
            print(f"   ✅ {result['message']}")
            print(f"   📊 Training time: {result['training_stats']['training_time']:.2f}s")
            print(f"   🎯 Final reward: {result['training_stats']['final_avg_reward']:.2f}")
        else:
            print(f"   ❌ Initialization failed: {response.status_code}")
            return False
        
        # Test simulation
        print("\n3. Testing traffic simulation...")
        for i in range(3):
            response = requests.get(f"{base_url}/rl/simulate", timeout=5)
            if response.status_code == 200:
                result = response.json()
                state = result['simulated_state']
                print(f"   Simulation {i+1}: {result['action_name']} | "
                      f"NS={state['vehicle_count_lane1']}, EW={state['vehicle_count_lane2']} | "
                      f"Confidence: {result['confidence']:.2f}")
            else:
                print(f"   ❌ Simulation failed: {response.status_code}")
        
        # Test signal decision
        print("\n4. Testing signal decision...")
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
        
        # Get training data
        print("\n5. Getting training data...")
        response = requests.get(f"{base_url}/rl/training_data", timeout=5)
        if response.status_code == 200:
            result = response.json()
            print(f"   ✅ Episodes trained: {len(result['episodes'])}")
            print(f"   📈 Final avg reward: {result['final_stats']['avg_reward']:.2f}")
            print(f"   ⏱️  Final avg waiting: {result['final_stats']['avg_waiting_time']:.2f}")
        else:
            print(f"   ❌ Training data failed: {response.status_code}")
        
        return True
        
    except requests.exceptions.ConnectionError:
        print("   ❌ Cannot connect to Flask server. Make sure it's running on localhost:5000")
        return False
    except Exception as e:
        print(f"   ❌ API test failed: {e}")
        return False

def main():
    """Main demo function"""
    print("🚦 RL Traffic Signal Optimization Demo")
    print("=" * 60)
    print("This demo will:")
    print("1. Train an RL agent on traffic scenarios")
    print("2. Test the agent with sample scenarios")
    print("3. Test Flask API endpoints (if server is running)")
    print("=" * 60)
    
    # Step 1: Train agent
    agent, training_stats = train_and_save_model()
    
    # Step 2: Test agent
    test_agent(agent)
    
    # Step 3: Test API (optional)
    print(f"\n{'='*60}")
    print("🌐 API Testing (Optional)")
    print("Make sure Flask server is running: python app.py")
    print("Then run: python rl_demo.py --api")
    
    if len(sys.argv) > 1 and sys.argv[1] == "--api":
        if demo_api_calls():
            print("\n🎉 All tests passed! RL system is ready for demo.")
        else:
            print("\n⚠️ Some API tests failed. Check Flask server.")
    else:
        print("\n✅ Local training and testing completed!")
        print("💡 To test API integration, run: python rl_demo.py --api")

if __name__ == "__main__":
    main()

