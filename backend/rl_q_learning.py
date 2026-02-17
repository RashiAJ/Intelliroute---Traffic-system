"""
Q-Learning Agent for Traffic Signal Optimization
Fast tabular Q-learning for hackathon demo
"""

import numpy as np
import random
import json
import time
from typing import Tuple, Dict, List
from rl_traffic_environment import TrafficEnvironment

class QLearningAgent:
    """
    Simple Q-learning agent for traffic signal control
    
    State space: [vehicle_count_lane1, vehicle_count_lane2, current_green_lane, ambulance_flag]
    Action space: [keep_current, switch_lane, ambulance_corridor]
    """
    
    def __init__(self, 
                 learning_rate=0.1, 
                 discount_factor=0.9, 
                 epsilon=0.1,
                 max_vehicles=20):
        
        self.learning_rate = learning_rate
        self.discount_factor = discount_factor
        self.epsilon = epsilon
        self.max_vehicles = max_vehicles
        
        # Q-table dimensions: [lane1_vehicles, lane2_vehicles, green_lane, ambulance_flag, action]
        self.q_table = np.zeros((max_vehicles + 1, max_vehicles + 1, 2, 2, 3))
        
        # Training statistics
        self.episode_rewards = []
        self.episode_waiting_times = []
        self.episode_lengths = []
        
        # Action names for debugging
        self.action_names = ["keep_current", "switch_lane", "ambulance_corridor"]
    
    def _state_to_index(self, state: np.ndarray) -> Tuple[int, int, int, int]:
        """Convert continuous state to Q-table indices"""
        lane1 = min(int(state[0]), self.max_vehicles)
        lane2 = min(int(state[1]), self.max_vehicles)
        green_lane = int(state[2])
        ambulance = int(state[3])
        
        return lane1, lane2, green_lane, ambulance
    
    def get_action(self, state: np.ndarray, training=True) -> int:
        """
        Get action using epsilon-greedy policy
        
        Args:
            state: Current environment state
            training: If True, use epsilon-greedy. If False, use greedy policy
            
        Returns:
            Action index (0, 1, or 2)
        """
        lane1, lane2, green_lane, ambulance = self._state_to_index(state)
        
        if training and random.random() < self.epsilon:
            # Random action (exploration)
            return random.randint(0, 2)
        else:
            # Greedy action (exploitation)
            q_values = self.q_table[lane1, lane2, green_lane, ambulance, :]
            return np.argmax(q_values)
    
    def update_q_table(self, state: np.ndarray, action: int, 
                      reward: float, next_state: np.ndarray, done: bool):
        """
        Update Q-table using Q-learning update rule
        
        Q(s,a) = Q(s,a) + α[r + γ*max_a'Q(s',a') - Q(s,a)]
        """
        lane1, lane2, green_lane, ambulance = self._state_to_index(state)
        next_lane1, next_lane2, next_green_lane, next_ambulance = self._state_to_index(next_state)
        
        # Current Q-value
        current_q = self.q_table[lane1, lane2, green_lane, ambulance, action]
        
        # Next state max Q-value
        if done:
            next_max_q = 0
        else:
            next_max_q = np.max(self.q_table[next_lane1, next_lane2, next_green_lane, next_ambulance, :])
        
        # Q-learning update
        target_q = reward + self.discount_factor * next_max_q
        self.q_table[lane1, lane2, green_lane, ambulance, action] = (
            current_q + self.learning_rate * (target_q - current_q)
        )
    
    def train_episode(self, env: TrafficEnvironment) -> Dict:
        """
        Train agent for one episode
        
        Returns:
            Dictionary with episode statistics
        """
        state = env.reset()
        total_reward = 0
        step_count = 0
        
        while True:
            # Get action
            action = self.get_action(state, training=True)
            
            # Execute action
            next_state, reward, done, info = env.step(action)
            
            # Update Q-table
            self.update_q_table(state, action, reward, next_state, done)
            
            # Update statistics
            total_reward += reward
            step_count += 1
            state = next_state
            
            if done:
                break
        
        # Store episode statistics
        episode_stats = {
            "total_reward": total_reward,
            "total_waiting_time": env.total_waiting_time,
            "episode_length": step_count,
            "final_state": env.get_state_dict()
        }
        
        self.episode_rewards.append(total_reward)
        self.episode_waiting_times.append(env.total_waiting_time)
        self.episode_lengths.append(step_count)
        
        return episode_stats
    
    def train(self, num_episodes=100, verbose=True) -> Dict:
        """
        Train the agent for multiple episodes
        
        Args:
            num_episodes: Number of training episodes
            verbose: Print training progress
            
        Returns:
            Training statistics
        """
        env = TrafficEnvironment()
        
        if verbose:
            print(f"🚀 Starting Q-learning training for {num_episodes} episodes...")
            print("=" * 60)
        
        start_time = time.time()
        
        for episode in range(num_episodes):
            episode_stats = self.train_episode(env)
            
            if verbose and (episode + 1) % 20 == 0:
                avg_reward = np.mean(self.episode_rewards[-20:])
                avg_waiting = np.mean(self.episode_waiting_times[-20:])
                print(f"Episode {episode + 1:3d} | Avg Reward: {avg_reward:6.2f} | "
                      f"Avg Waiting: {avg_waiting:6.2f} | Epsilon: {self.epsilon:.3f}")
        
        training_time = time.time() - start_time
        
        # Calculate final statistics
        training_stats = {
            "num_episodes": num_episodes,
            "training_time": training_time,
            "final_avg_reward": np.mean(self.episode_rewards[-10:]),
            "final_avg_waiting_time": np.mean(self.episode_waiting_times[-10:]),
            "episode_rewards": self.episode_rewards,
            "episode_waiting_times": self.episode_waiting_times,
            "episode_lengths": self.episode_lengths
        }
        
        if verbose:
            print("=" * 60)
            print(f"✅ Training completed in {training_time:.2f} seconds")
            print(f"📊 Final avg reward: {training_stats['final_avg_reward']:.2f}")
            print(f"⏱️  Final avg waiting time: {training_stats['final_avg_waiting_time']:.2f}")
        
        return training_stats
    
    def get_best_action(self, state: np.ndarray) -> Dict:
        """
        Get best action for given state (no exploration)
        
        Args:
            state: Current environment state
            
        Returns:
            Dictionary with action info
        """
        action = self.get_action(state, training=False)
        lane1, lane2, green_lane, ambulance = self._state_to_index(state)
        
        q_values = self.q_table[lane1, lane2, green_lane, ambulance, :]
        
        return {
            "action": int(action),
            "action_name": self.action_names[action],
            "q_values": q_values.tolist(),
            "confidence": float(np.max(q_values) - np.min(q_values))
        }
    
    def save_model(self, filepath: str):
        """Save Q-table and training statistics"""
        model_data = {
            "q_table": self.q_table.tolist(),
            "learning_rate": self.learning_rate,
            "discount_factor": self.discount_factor,
            "epsilon": self.epsilon,
            "max_vehicles": self.max_vehicles,
            "episode_rewards": self.episode_rewards,
            "episode_waiting_times": self.episode_waiting_times,
            "episode_lengths": self.episode_lengths
        }
        
        with open(filepath, 'w') as f:
            json.dump(model_data, f, indent=2)
    
    def load_model(self, filepath: str):
        """Load Q-table and training statistics"""
        with open(filepath, 'r') as f:
            model_data = json.load(f)
        
        self.q_table = np.array(model_data["q_table"])
        self.learning_rate = model_data["learning_rate"]
        self.discount_factor = model_data["discount_factor"]
        self.epsilon = model_data["epsilon"]
        self.max_vehicles = model_data["max_vehicles"]
        self.episode_rewards = model_data["episode_rewards"]
        self.episode_waiting_times = model_data["episode_waiting_times"]
        self.episode_lengths = model_data["episode_lengths"]

def quick_demo():
    """
    Quick demo function for hackathon
    Trains agent and shows results
    """
    print("🎯 RL Traffic Signal Optimization Demo")
    print("=" * 50)
    
    # Create and train agent
    agent = QLearningAgent(learning_rate=0.2, epsilon=0.3)
    training_stats = agent.train(num_episodes=50, verbose=True)
    
    # Test trained agent
    print("\n🧪 Testing trained agent...")
    env = TrafficEnvironment()
    state = env.reset()
    
    for step in range(10):
        action_info = agent.get_best_action(state)
        next_state, reward, done, info = env.step(action_info["action"])
        
        print(f"Step {step + 1}: {action_info['action_name']} | "
              f"Reward: {reward:.2f} | Waiting: {info['waiting_time']:.1f}")
        
        state = next_state
        if done:
            break
    
    # Save model
    agent.save_model("rl_traffic_model.json")
    print(f"\n💾 Model saved to rl_traffic_model.json")
    
    return agent, training_stats

if __name__ == "__main__":
    agent, stats = quick_demo()

