"""
RL Traffic Signal Environment
Simulates a 2-lane junction for reinforcement learning optimization
"""

import numpy as np
import random
from typing import Tuple, Dict, List
import json
import time

class TrafficEnvironment:
    """
    Simple 2-lane traffic junction environment for RL training
    
    State: [vehicle_count_lane1, vehicle_count_lane2, current_green_lane, ambulance_flag]
    Actions: 0=keep_current, 1=switch_lane, 2=ambulance_corridor
    Reward: minimize waiting time + ambulance priority bonus
    """
    
    def __init__(self, max_vehicles_per_lane=20):
        self.max_vehicles_per_lane = max_vehicles_per_lane
        self.reset()
        
    def reset(self) -> np.ndarray:
        """Reset environment to initial state"""
        # Random initial vehicle counts
        self.vehicle_count_lane1 = random.randint(0, self.max_vehicles_per_lane)
        self.vehicle_count_lane2 = random.randint(0, self.max_vehicles_per_lane)
        
        # Random initial green lane (0 or 1)
        self.current_green_lane = random.randint(0, 1)
        
        # No ambulance initially
        self.ambulance_flag = 0
        self.ambulance_timer = 0
        
        # Track waiting times for reward calculation
        self.total_waiting_time = 0
        self.step_count = 0
        
        return self._get_state()
    
    def _get_state(self) -> np.ndarray:
        """Get current state as numpy array"""
        return np.array([
            self.vehicle_count_lane1,
            self.vehicle_count_lane2, 
            self.current_green_lane,
            self.ambulance_flag
        ])
    
    def step(self, action: int) -> Tuple[np.ndarray, float, bool, Dict]:
        """
        Execute action and return (next_state, reward, done, info)
        
        Actions:
        0: Keep current green lane
        1: Switch to other lane
        2: Activate ambulance green corridor
        """
        self.step_count += 1
        
        # Calculate waiting time before action
        waiting_time_before = self._calculate_waiting_time()
        
        # Execute action
        reward = 0
        info = {"action_taken": action}
        
        if action == 0:  # Keep current
            reward = self._reward_keep_current()
            info["action_name"] = "keep_current"
            
        elif action == 1:  # Switch lane
            self.current_green_lane = 1 - self.current_green_lane
            reward = self._reward_switch_lane()
            info["action_name"] = "switch_lane"
            
        elif action == 2:  # Ambulance corridor
            if self.ambulance_flag:
                reward = self._reward_ambulance_corridor()
                self.ambulance_timer = 3  # Ambulance gets 3 steps of priority
            else:
                reward = -1  # Penalty for unnecessary ambulance action
            info["action_name"] = "ambulance_corridor"
        
        # Simulate traffic flow
        self._simulate_traffic_flow()
        
        # Randomly spawn ambulance (5% chance)
        if random.random() < 0.05 and self.ambulance_flag == 0:
            self.ambulance_flag = 1
            self.ambulance_timer = 5
            info["ambulance_spawned"] = True
        
        # Handle ambulance timer
        if self.ambulance_timer > 0:
            self.ambulance_timer -= 1
            if self.ambulance_timer == 0:
                self.ambulance_flag = 0
                info["ambulance_cleared"] = True
        
        # Calculate total reward
        waiting_time_after = self._calculate_waiting_time()
        waiting_reward = -(waiting_time_after - waiting_time_before)
        total_reward = reward + waiting_reward
        
        self.total_waiting_time += waiting_time_after
        
        # Episode ends after 50 steps or when both lanes are clear
        done = (self.step_count >= 50 or 
                (self.vehicle_count_lane1 == 0 and self.vehicle_count_lane2 == 0))
        
        info.update({
            "waiting_time": waiting_time_after,
            "total_waiting_time": self.total_waiting_time,
            "step": self.step_count,
            "ambulance_active": self.ambulance_flag == 1
        })
        
        return self._get_state(), total_reward, done, info
    
    def _calculate_waiting_time(self) -> float:
        """Calculate total waiting time for both lanes"""
        # Red lane vehicles wait, green lane vehicles move (reduced count)
        if self.current_green_lane == 0:  # Lane 1 green
            waiting = self.vehicle_count_lane2  # Lane 2 waits
        else:  # Lane 2 green
            waiting = self.vehicle_count_lane1  # Lane 1 waits
        
        # Ambulance gets priority - no waiting if ambulance corridor active
        if self.ambulance_flag and self.ambulance_timer > 0:
            waiting *= 0.1  # 90% reduction in waiting time
        
        return waiting
    
    def _reward_keep_current(self) -> float:
        """Reward for keeping current green lane"""
        # Good if current lane has more vehicles
        if self.current_green_lane == 0:
            return 1.0 if self.vehicle_count_lane1 > self.vehicle_count_lane2 else -0.5
        else:
            return 1.0 if self.vehicle_count_lane2 > self.vehicle_count_lane1 else -0.5
    
    def _reward_switch_lane(self) -> float:
        """Reward for switching lanes"""
        # Good if switching to lane with more vehicles
        if self.current_green_lane == 0:  # Now lane 1 is green
            return 1.0 if self.vehicle_count_lane1 > self.vehicle_count_lane2 else -0.5
        else:  # Now lane 2 is green
            return 1.0 if self.vehicle_count_lane2 > self.vehicle_count_lane1 else -0.5
    
    def _reward_ambulance_corridor(self) -> float:
        """Big reward for ambulance corridor activation"""
        return 10.0  # High reward for ambulance priority
    
    def _simulate_traffic_flow(self):
        """Simulate vehicles moving through and arriving"""
        # Vehicles move through green lane (reduce count)
        if self.current_green_lane == 0:
            self.vehicle_count_lane1 = max(0, self.vehicle_count_lane1 - random.randint(1, 3))
        else:
            self.vehicle_count_lane2 = max(0, self.vehicle_count_lane2 - random.randint(1, 3))
        
        # New vehicles arrive randomly
        if random.random() < 0.3:  # 30% chance of new vehicle
            lane = random.randint(0, 1)
            if lane == 0 and self.vehicle_count_lane1 < self.max_vehicles_per_lane:
                self.vehicle_count_lane1 += 1
            elif lane == 1 and self.vehicle_count_lane2 < self.max_vehicles_per_lane:
                self.vehicle_count_lane2 += 1
    
    def get_state_dict(self) -> Dict:
        """Get current state as dictionary for API"""
        return {
            "vehicle_count_lane1": int(self.vehicle_count_lane1),
            "vehicle_count_lane2": int(self.vehicle_count_lane2),
            "current_green_lane": int(self.current_green_lane),
            "ambulance_flag": int(self.ambulance_flag),
            "ambulance_timer": int(self.ambulance_timer),
            "total_waiting_time": float(self.total_waiting_time),
            "step_count": int(self.step_count)
        }
    
    def set_state(self, state_dict: Dict):
        """Set environment state from dictionary"""
        self.vehicle_count_lane1 = state_dict.get("vehicle_count_lane1", 0)
        self.vehicle_count_lane2 = state_dict.get("vehicle_count_lane2", 0)
        self.current_green_lane = state_dict.get("current_green_lane", 0)
        self.ambulance_flag = state_dict.get("ambulance_flag", 0)
        self.ambulance_timer = state_dict.get("ambulance_timer", 0)
        self.total_waiting_time = state_dict.get("total_waiting_time", 0)
        self.step_count = state_dict.get("step_count", 0)

