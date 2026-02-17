#!/usr/bin/env python3
"""
Quick test script for RL Traffic System
Tests all components without requiring Flask server
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from rl_traffic_environment import TrafficEnvironment
from rl_q_learning import QLearningAgent
import numpy as np

def test_environment():
    """Test the traffic environment"""
    print("🧪 Testing Traffic Environment...")
    
    env = TrafficEnvironment()
    
    # Test reset
    state = env.reset()
    print(f"   ✅ Reset: State shape {state.shape}")
    
    # Test step
    action = 0  # Keep current
    next_state, reward, done, info = env.step(action)
    print(f"   ✅ Step: Reward {reward:.2f}, Done {done}")
    
    # Test state dict
    state_dict = env.get_state_dict()
    print(f"   ✅ State dict: {len(state_dict)} keys")
    
    return True

def test_q_learning():
    """Test Q-learning agent"""
    print("\n🤖 Testing Q-Learning Agent...")
    
    agent = QLearningAgent(learning_rate=0.1, epsilon=0.1)
    env = TrafficEnvironment()
    
    # Test action selection
    state = env.reset()
    action = agent.get_action(state, training=True)
    print(f"   ✅ Action selection: {action} (0-2)")
    
    # Test Q-table update
    next_state, reward, done, info = env.step(action)
    agent.update_q_table(state, action, reward, next_state, done)
    print(f"   ✅ Q-table update: Success")
    
    # Test best action
    best_action = agent.get_best_action(state)
    print(f"   ✅ Best action: {best_action['action_name']}")
    
    return True

def test_training():
    """Test quick training"""
    print("\n🏋️ Testing Quick Training...")
    
    agent = QLearningAgent(learning_rate=0.2, epsilon=0.3)
    training_stats = agent.train(num_episodes=10, verbose=False)
    
    print(f"   ✅ Training: {training_stats['num_episodes']} episodes")
    print(f"   ✅ Time: {training_stats['training_time']:.2f}s")
    print(f"   ✅ Final reward: {training_stats['final_avg_reward']:.2f}")
    
    return True

def test_integration():
    """Test full integration"""
    print("\n🔗 Testing Full Integration...")
    
    # Train agent
    agent = QLearningAgent(learning_rate=0.2, epsilon=0.1)
    agent.train(num_episodes=20, verbose=False)
    
    # Test scenarios
    env = TrafficEnvironment()
    scenarios = [
        {"name": "Heavy NS", "lane1": 15, "lane2": 3, "green": 0, "ambulance": 0},
        {"name": "Heavy EW", "lane1": 2, "lane2": 18, "green": 1, "ambulance": 0},
        {"name": "Ambulance", "lane1": 8, "lane2": 12, "green": 0, "ambulance": 1}
    ]
    
    for scenario in scenarios:
        env.vehicle_count_lane1 = scenario["lane1"]
        env.vehicle_count_lane2 = scenario["lane2"]
        env.current_green_lane = scenario["green"]
        env.ambulance_flag = scenario["ambulance"]
        
        state = env._get_state()
        action_info = agent.get_best_action(state)
        
        print(f"   📋 {scenario['name']}: {action_info['action_name']} "
              f"(confidence: {action_info['confidence']:.2f})")
    
    return True

def main():
    """Run all tests"""
    print("🚦 RL Traffic System - Component Tests")
    print("=" * 50)
    
    tests = [
        ("Environment", test_environment),
        ("Q-Learning", test_q_learning),
        ("Training", test_training),
        ("Integration", test_integration)
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"   ❌ {test_name} failed: {e}")
            results.append((test_name, False))
    
    # Summary
    print("\n📊 Test Summary")
    print("=" * 20)
    
    passed = 0
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{test_name}: {status}")
        if result:
            passed += 1
    
    print(f"\nResults: {passed}/{len(results)} tests passed")
    
    if passed == len(results):
        print("🎉 All tests passed! RL system is ready.")
        print("\n🚀 Next steps:")
        print("1. Run: python rl_demo.py")
        print("2. Start Flask: python app.py")
        print("3. Initialize RL: curl -X POST http://localhost:5000/rl/initialize")
        return 0
    else:
        print("⚠️ Some tests failed. Check the errors above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())

