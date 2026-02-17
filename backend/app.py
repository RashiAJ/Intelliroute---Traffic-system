from flask import Flask, jsonify, request, Response, send_from_directory
from flask_cors import CORS
import random
import time
import threading
import os
import cv2
import base64
import numpy as np
from camera_manager import get_camera_manager
from rl_q_learning import QLearningAgent
from rl_traffic_environment import TrafficEnvironment

app = Flask(__name__)
CORS(app)

# Global state for 4-way junction
state = {
    "vehicle_counts": {
        "north": 0,
        "south": 0, 
        "east": 0,
        "west": 0
    },
    "live_cameras": False,  # Flag to indicate if live cameras are active
    "latest_frame": None,  # Store latest camera frame for streaming
    "signals": {
        "north": {"color": "red", "seconds_remaining": 30},
        "south": {"color": "red", "seconds_remaining": 30},
        "east": {"color": "green", "seconds_remaining": 25},
        "west": {"color": "green", "seconds_remaining": 25}
    },
    "ambulance_detected": False,
    "green_corridor": False,
    "ambulance_count": 0,
    "ambulance_from": None,  # direction ambulance is coming from
    "ambulance_to": None,    # direction ambulance is going to
    "manual_override": False,  # manual override mode
    "rl_auto_mode": False,  # RL automatic control mode
    "rl_decision_interval": 10,  # seconds between RL decisions
    "last_rl_decision": 0,  # timestamp of last RL decision
    "history": [],  # list of dicts: {"timestamp": int, "vehicles_per_min": int, "congestion": str}
    "rl_enabled": False,  # RL optimization enabled
    "rl_training_stats": []  # RL training statistics
}

# Global RL components
rl_agent = None
rl_environment = None

colors = ["green", "yellow", "red"]
cycle_durations = {"green": 25, "yellow": 5, "red": 30}


def update_vehicle_counts():
    """Update vehicle counts from live cameras or simulation"""
    camera_manager = get_camera_manager()
    
    if state["live_cameras"] and camera_manager.running:
        # Get live counts from cameras
        live_counts = camera_manager.get_vehicle_counts()
        state["vehicle_counts"] = live_counts
    else:
        # Fallback to simulation
        for direction in ["north", "south", "east", "west"]:
            current_count = state["vehicle_counts"][direction]
            signal_color = state["signals"][direction]["color"]
            
            if signal_color == "green":
                # Vehicles moving through - decrease count
                decrease = random.randint(2, 6)
                new_count = max(0, current_count - decrease)
            elif signal_color == "red":
                # Vehicles waiting - increase count
                increase = random.randint(1, 4)
                new_count = current_count + increase
            else:  # yellow
                # Slight decrease as some vehicles proceed cautiously
                decrease = random.randint(0, 2)
                new_count = max(0, current_count - decrease)
            
            # Add some natural variation
            variation = random.randint(-1, 1)
            state["vehicle_counts"][direction] = max(0, new_count + variation)

def simulate_background():
    while True:
        update_vehicle_counts()

        # Calculate total vehicles for history
        total_vehicles = sum(state["vehicle_counts"].values())
        
        # Append history every 5 seconds
        ts = int(time.time())
        congestion_level = "low"
        if total_vehicles > 60:
            congestion_level = "high"
        elif total_vehicles > 40:
            congestion_level = "medium"
        state["history"].append({
            "timestamp": ts,
            "vehicles_per_min": total_vehicles,
            "congestion": congestion_level
        })
        if len(state["history"]) > 120:
            state["history"] = state["history"][-120:]

        # Randomly simulate ambulance detection
        if random.random() < 0.05:  # 5% chance
            state["ambulance_detected"] = True
            state["green_corridor"] = True
            state["ambulance_count"] = random.randint(1, 3)
            # Randomly assign ambulance route
            directions = ["north", "south", "east", "west"]
            state["ambulance_from"] = random.choice(directions)
            state["ambulance_to"] = random.choice([d for d in directions if d != state["ambulance_from"]])
        else:
            state["ambulance_detected"] = False
            state["green_corridor"] = False
            state["ambulance_count"] = 0
            state["ambulance_from"] = None
            state["ambulance_to"] = None

        time.sleep(5)


def signal_controller():
    # 4-way junction signal coordination with smart switching
    # North-South and East-West alternate, but switch early if one side is clear
    phase = 0  # 0: North-South green, 1: East-West green
    phase_timer = 0
    phase_duration = 30  # seconds per phase
    min_green_time = 10  # minimum time before early switch is allowed
    
    while True:
        if state["manual_override"]:
            # Manual override: all signals yellow
            for direction in ["north", "south", "east", "west"]:
                state["signals"][direction]["color"] = "yellow"
                state["signals"][direction]["seconds_remaining"] = 999  # Indefinite
            time.sleep(1)
            continue
            
        if state["green_corridor"] and state["ambulance_from"] and state["ambulance_to"]:
            # Emergency: create green corridor for ambulance route
            # Set signals green for ambulance's path, red for others
            for direction in ["north", "south", "east", "west"]:
                if direction in [state["ambulance_from"], state["ambulance_to"]]:
                    state["signals"][direction]["color"] = "green"
                    state["signals"][direction]["seconds_remaining"] = 10
                else:
                    state["signals"][direction]["color"] = "red"
                    state["signals"][direction]["seconds_remaining"] = 10
            time.sleep(1)
            continue

        # RL Auto Mode: Let RL algorithm control signals
        if state["rl_auto_mode"] and state["rl_enabled"]:
            current_time = int(time.time())
            time_since_last_decision = current_time - state["last_rl_decision"]
            
            # Make RL decision at specified intervals
            if time_since_last_decision >= state["rl_decision_interval"]:
                rl_decision = get_rl_decision_and_apply()
                if rl_decision:
                    print(f"🤖 RL Auto Mode: {rl_decision['action_name']} applied")
                    # Reset phase timer to allow RL to control timing
                    phase_timer = 0
            time.sleep(1)
            continue

        # Check for early switch conditions (smart traffic management)
        should_switch_early = False
        
        if phase == 0:  # North-South currently green
            # Check if both North and South have 0 vehicles
            if (state["vehicle_counts"]["north"] == 0 and 
                state["vehicle_counts"]["south"] == 0 and 
                phase_timer <= (phase_duration - min_green_time)):
                should_switch_early = True
        else:  # East-West currently green
            # Check if both East and West have 0 vehicles
            if (state["vehicle_counts"]["east"] == 0 and 
                state["vehicle_counts"]["west"] == 0 and 
                phase_timer <= (phase_duration - min_green_time)):
                should_switch_early = True

        # Normal 4-way operation with smart switching
        if phase_timer <= 0 or should_switch_early:
            phase = 1 - phase  # Switch phase
            phase_timer = phase_duration
            
            if phase == 0:  # North-South green, East-West red
                for direction in ["north", "south"]:
                    state["signals"][direction]["color"] = "green"
                    state["signals"][direction]["seconds_remaining"] = phase_duration
                for direction in ["east", "west"]:
                    state["signals"][direction]["color"] = "red"
                    state["signals"][direction]["seconds_remaining"] = phase_duration
            else:  # East-West green, North-South red
                for direction in ["east", "west"]:
                    state["signals"][direction]["color"] = "green"
                    state["signals"][direction]["seconds_remaining"] = phase_duration
                for direction in ["north", "south"]:
                    state["signals"][direction]["color"] = "red"
                    state["signals"][direction]["seconds_remaining"] = phase_duration
        else:
            phase_timer -= 1
            # Update all signal timers
            for direction in ["north", "south", "east", "west"]:
                state["signals"][direction]["seconds_remaining"] = max(0, state["signals"][direction]["seconds_remaining"] - 1)

        time.sleep(1)


@app.route("/vehicle_count")
def vehicle_count():
    return jsonify(state["vehicle_counts"])


@app.route("/signal_status", methods=["GET", "POST"])
def signal_status():
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        
        # Handle manual override toggle
        if "manual_override" in data:
            state["manual_override"] = data["manual_override"]
            # Disable RL auto mode when manual override is enabled
            if state["manual_override"]:
                state["rl_auto_mode"] = False
            return jsonify({"ok": True, "manual_override": state["manual_override"]})
        
        # Handle RL auto mode toggle
        if "rl_auto_mode" in data:
            state["rl_auto_mode"] = data["rl_auto_mode"]
            # Disable manual override when RL auto mode is enabled
            if state["rl_auto_mode"]:
                state["manual_override"] = False
            return jsonify({"ok": True, "rl_auto_mode": state["rl_auto_mode"]})
        
        # Handle RL decision interval update
        if "rl_decision_interval" in data:
            interval = data["rl_decision_interval"]
            if 5 <= interval <= 60:  # Valid range: 5-60 seconds
                state["rl_decision_interval"] = interval
                return jsonify({"ok": True, "rl_decision_interval": state["rl_decision_interval"]})
            else:
                return jsonify({"ok": False, "error": "interval must be between 5-60 seconds"}), 400
        
        # Handle individual signal override
        direction = data.get("direction")
        color = data.get("color")
        if direction in state["signals"] and color in colors:
            state["signals"][direction]["color"] = color
            state["signals"][direction]["seconds_remaining"] = cycle_durations[color]
            return jsonify({"ok": True, "overridden_to": color, "direction": direction})
        return jsonify({"ok": False, "error": "invalid direction or color"}), 400
    
    return jsonify({
        "signals": state["signals"],
        "manual_override": state["manual_override"],
        "rl_auto_mode": state["rl_auto_mode"],
        "rl_decision_interval": state["rl_decision_interval"],
        "last_rl_decision": state["last_rl_decision"]
    })


@app.route("/alerts")
def alerts():
    return jsonify({
        "ambulance_detected": state["ambulance_detected"],
        "green_corridor": state["green_corridor"],
        "ambulance_count": state["ambulance_count"],
        "ambulance_from": state["ambulance_from"],
        "ambulance_to": state["ambulance_to"]
    })


@app.route("/traffic_data")
def traffic_data():
    return jsonify({"history": state["history"][-60:]})

@app.route("/camera_status")
def camera_status():
    """Get camera system status"""
    camera_manager = get_camera_manager()
    return jsonify({
        "live_cameras": state["live_cameras"],
        "cameras_running": camera_manager.running,
        "camera_configs": camera_manager.config["cameras"]
    })

@app.route("/camera_control", methods=["POST"])
def camera_control():
    """Control camera system (start/stop)"""
    data = request.get_json(silent=True) or {}
    action = data.get("action")
    
    camera_manager = get_camera_manager()
    
    if action == "start":
        try:
            camera_manager.start_cameras()
            state["live_cameras"] = True
            return jsonify({"ok": True, "message": "Cameras started successfully"})
        except Exception as e:
            return jsonify({"ok": False, "error": str(e)}), 500
    
    elif action == "stop":
        try:
            camera_manager.stop_cameras()
            state["live_cameras"] = False
            return jsonify({"ok": True, "message": "Cameras stopped successfully"})
        except Exception as e:
            return jsonify({"ok": False, "error": str(e)}), 500
    
    elif action == "toggle":
        try:
            if state["live_cameras"]:
                camera_manager.stop_cameras()
                state["live_cameras"] = False
                message = "Cameras stopped"
            else:
                camera_manager.start_cameras()
                state["live_cameras"] = True
                message = "Cameras started"
            return jsonify({"ok": True, "message": message, "live_cameras": state["live_cameras"]})
        except Exception as e:
            return jsonify({"ok": False, "error": str(e)}), 500
    
    else:
        return jsonify({"ok": False, "error": "Invalid action. Use 'start', 'stop', or 'toggle'"}), 400

@app.route("/camera_config", methods=["GET", "POST"])
def camera_config():
    """Get or update camera configuration"""
    camera_manager = get_camera_manager()
    
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        direction = data.get("direction")
        config = data.get("config", {})
        
        if direction and direction in camera_manager.config["cameras"]:
            camera_manager.update_camera_config(direction, config)
            return jsonify({"ok": True, "message": f"Updated {direction} camera config"})
        else:
            return jsonify({"ok": False, "error": "Invalid direction"}), 400
    
    return jsonify(camera_manager.config)

@app.route("/test_camera/<direction>")
def test_camera(direction):
    """Test if a specific camera is working"""
    camera_manager = get_camera_manager()
    is_working = camera_manager.test_camera(direction)
    return jsonify({
        "direction": direction,
        "working": is_working,
        "message": "Camera is working" if is_working else "Camera not accessible"
    })

@app.route("/video_feed")
def video_feed():
    """Stream live video feed"""
    print("🎥 Video feed endpoint accessed")
    
    def generate_frames():
        # Use the global camera manager instance
        if state["live_cameras"] and camera_manager.running:
            print("🎥 Generating live frames...")
            while True:
                # Get the latest frame from the camera manager
                if camera_manager.latest_frame is not None:
                    frame = camera_manager.latest_frame.copy()
                    
                    # Add vehicle count overlay
                    count = state["vehicle_counts"]["north"]
                    cv2.putText(frame, f"North: {count} vehicles", (10, 30), 
                               cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                    
                    # Add timestamp
                    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
                    cv2.putText(frame, timestamp, (10, 70), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                    
                    # Encode frame as JPEG
                    ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
                    frame_bytes = buffer.tobytes()
                    
                    yield (b'--frame\r\n'
                           b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
                else:
                    # Create a placeholder while waiting for camera
                    placeholder = np.zeros((480, 640, 3), dtype=np.uint8)
                    cv2.putText(placeholder, "Loading Camera...", (200, 240), 
                               cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
                    
                    ret, buffer = cv2.imencode('.jpg', placeholder)
                    frame_bytes = buffer.tobytes()
                    
                    yield (b'--frame\r\n'
                           b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
                
                time.sleep(0.033)  # ~30 FPS
        else:
            print("🎥 Generating simulation frames...")
            # Return simulation placeholder
            placeholder = np.zeros((480, 640, 3), dtype=np.uint8)
            cv2.putText(placeholder, "SIMULATION MODE", (150, 200), 
                       cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 255, 255), 3)
            cv2.putText(placeholder, "No Live Camera", (200, 250), 
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            
            while True:
                ret, buffer = cv2.imencode('.jpg', placeholder)
                frame = buffer.tobytes()
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
                time.sleep(0.1)
    
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route("/video_frame")
def video_frame():
    """Get a single frame as base64 (for static display)"""
    if camera_manager.latest_frame is not None:
        ret, buffer = cv2.imencode('.jpg', camera_manager.latest_frame)
        frame_base64 = base64.b64encode(buffer.tobytes()).decode('utf-8')
        return jsonify({"frame": frame_base64, "timestamp": time.time()})
    else:
        return jsonify({"frame": None, "message": "No frame available"})

@app.route("/debug_camera")
def debug_camera():
    """Debug endpoint to check camera manager state"""
    return jsonify({
        "live_cameras": state["live_cameras"],
        "camera_running": camera_manager.running,
        "latest_frame_available": camera_manager.latest_frame is not None,
        "latest_frame_shape": camera_manager.latest_frame.shape if camera_manager.latest_frame is not None else None,
        "vehicle_counts": camera_manager.vehicle_counts,
        "threads": list(camera_manager.threads.keys())
    })

@app.route("/video_page")
def video_page():
    """Serve the video feed HTML page"""
    return send_from_directory('static', 'video_feed.html')

# ============================================================================
# RL TRAFFIC OPTIMIZATION ENDPOINTS
# ============================================================================

@app.route("/rl/initialize", methods=["POST"])
def rl_initialize():
    """Initialize RL agent and environment"""
    global rl_agent, rl_environment
    
    try:
        data = request.get_json(silent=True) or {}
        num_episodes = data.get("episodes", 50)
        
        # Create RL components
        rl_agent = QLearningAgent(learning_rate=0.2, epsilon=0.3)
        rl_environment = TrafficEnvironment()
        
        # Train agent
        print(f"🤖 Training RL agent for {num_episodes} episodes...")
        training_stats = rl_agent.train(num_episodes=num_episodes, verbose=False)
        
        # Store training stats
        state["rl_training_stats"] = training_stats
        state["rl_enabled"] = True
        
        return jsonify({
            "ok": True,
            "message": f"RL agent trained successfully",
            "training_stats": {
                "episodes": training_stats["num_episodes"],
                "training_time": training_stats["training_time"],
                "final_avg_reward": training_stats["final_avg_reward"],
                "final_avg_waiting_time": training_stats["final_avg_waiting_time"]
            }
        })
        
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/rl/signal_decision", methods=["POST"])
def rl_signal_decision():
    """Get RL-based signal decision for current state"""
    global rl_agent, rl_environment
    
    if not rl_agent or not rl_environment:
        return jsonify({"ok": False, "error": "RL agent not initialized"}), 400
    
    try:
        data = request.get_json(silent=True) or {}
        
        # Get current state from request or use current traffic state
        if "state" in data:
            # Use provided state
            current_state = np.array([
                data["state"].get("vehicle_count_lane1", 0),
                data["state"].get("vehicle_count_lane2", 0),
                data["state"].get("current_green_lane", 0),
                data["state"].get("ambulance_flag", 0)
            ])
        else:
            # Convert current 4-way junction state to 2-lane state
            # Map 4-way to 2-lane: North+South vs East+West
            lane1_vehicles = state["vehicle_counts"]["north"] + state["vehicle_counts"]["south"]
            lane2_vehicles = state["vehicle_counts"]["east"] + state["vehicle_counts"]["west"]
            
            # Determine current green lane (0=NS, 1=EW)
            current_green = 0 if state["signals"]["north"]["color"] == "green" else 1
            ambulance_flag = 1 if state["ambulance_detected"] else 0
            
            current_state = np.array([lane1_vehicles, lane2_vehicles, current_green, ambulance_flag])
        
        # Get best action from RL agent
        action_info = rl_agent.get_best_action(current_state)
        
        # Convert action to signal timing recommendations
        signal_timings = _convert_rl_action_to_signals(action_info["action"], current_state)
        
        return jsonify({
            "ok": True,
            "action": action_info["action"],
            "action_name": action_info["action_name"],
            "confidence": action_info["confidence"],
            "q_values": action_info["q_values"],
            "current_state": current_state.tolist(),
            "recommended_signals": signal_timings,
            "reasoning": _get_action_reasoning(action_info["action"], current_state)
        })
        
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/rl/simulate", methods=["GET", "POST"])
def rl_simulate():
    """Generate random traffic simulation and get RL recommendation"""
    global rl_agent, rl_environment
    
    if not rl_agent or not rl_environment:
        return jsonify({"ok": False, "error": "RL agent not initialized"}), 400
    
    try:
        # Generate random traffic state
        rl_environment.reset()
        current_state = rl_environment._get_state()
        state_dict = rl_environment.get_state_dict()
        
        # Get RL recommendation
        action_info = rl_agent.get_best_action(current_state)
        signal_timings = _convert_rl_action_to_signals(action_info["action"], current_state)
        
        return jsonify({
            "ok": True,
            "simulated_state": state_dict,
            "action": action_info["action"],
            "action_name": action_info["action_name"],
            "confidence": action_info["confidence"],
            "recommended_signals": signal_timings,
            "reasoning": _get_action_reasoning(action_info["action"], current_state),
            "timestamp": time.time()
        })
        
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/rl/status")
def rl_status():
    """Get RL system status and training statistics"""
    global rl_agent, rl_environment
    
    status = {
        "rl_enabled": state["rl_enabled"],
        "agent_initialized": rl_agent is not None,
        "environment_initialized": rl_environment is not None,
        "training_stats": state["rl_training_stats"]
    }
    
    if rl_agent:
        status["agent_info"] = {
            "learning_rate": rl_agent.learning_rate,
            "discount_factor": rl_agent.discount_factor,
            "epsilon": rl_agent.epsilon,
            "episodes_trained": len(rl_agent.episode_rewards)
        }
    
    return jsonify(status)

@app.route("/rl/training_data")
def rl_training_data():
    """Get training data for dashboard visualization"""
    global rl_agent
    
    if not rl_agent:
        return jsonify({"ok": False, "error": "RL agent not initialized"}), 400
    
    # Prepare data for charts
    episodes = list(range(1, len(rl_agent.episode_rewards) + 1))
    
    # Smooth the data for better visualization (moving average)
    window_size = max(1, len(episodes) // 20)  # 20 data points max
    
    def moving_average(data, window):
        if len(data) < window:
            return data
        return [np.mean(data[max(0, i-window):i+1]) for i in range(len(data))]
    
    smoothed_rewards = moving_average(rl_agent.episode_rewards, window_size)
    smoothed_waiting = moving_average(rl_agent.episode_waiting_times, window_size)
    
    return jsonify({
        "ok": True,
        "episodes": episodes[::max(1, len(episodes)//50)],  # Max 50 data points
        "rewards": smoothed_rewards[::max(1, len(smoothed_rewards)//50)],
        "waiting_times": smoothed_waiting[::max(1, len(smoothed_waiting)//50)],
        "final_stats": {
            "avg_reward": np.mean(rl_agent.episode_rewards[-10:]) if rl_agent.episode_rewards else 0,
            "avg_waiting_time": np.mean(rl_agent.episode_waiting_times[-10:]) if rl_agent.episode_waiting_times else 0
        }
    })

@app.route("/rl/auto_mode", methods=["GET", "POST"])
def rl_auto_mode():
    """Get or set RL auto mode status"""
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        
        if "enabled" in data:
            state["rl_auto_mode"] = data["enabled"]
            # Disable manual override when RL auto mode is enabled
            if state["rl_auto_mode"]:
                state["manual_override"] = False
            return jsonify({"ok": True, "rl_auto_mode": state["rl_auto_mode"]})
        
        if "interval" in data:
            interval = data["interval"]
            if 5 <= interval <= 60:
                state["rl_decision_interval"] = interval
                return jsonify({"ok": True, "rl_decision_interval": state["rl_decision_interval"]})
            else:
                return jsonify({"ok": False, "error": "interval must be between 5-60 seconds"}), 400
        
        return jsonify({"ok": False, "error": "invalid parameters"}), 400
    
    return jsonify({
        "rl_auto_mode": state["rl_auto_mode"],
        "rl_decision_interval": state["rl_decision_interval"],
        "last_rl_decision": state["last_rl_decision"],
        "time_since_last_decision": int(time.time()) - state["last_rl_decision"]
    })

@app.route("/rl/force_decision", methods=["POST"])
def rl_force_decision():
    """Force an immediate RL decision and apply it"""
    if not state["rl_enabled"]:
        return jsonify({"ok": False, "error": "RL agent not initialized"}), 400
    
    rl_decision = get_rl_decision_and_apply()
    if rl_decision:
        return jsonify({
            "ok": True,
            "decision": rl_decision,
            "message": f"RL decision applied: {rl_decision['action_name']}"
        })
    else:
        return jsonify({"ok": False, "error": "Failed to get RL decision"}), 500

def _convert_rl_action_to_signals(action: int, state: np.ndarray) -> dict:
    """Convert RL action to 4-way junction signal timings"""
    lane1_vehicles, lane2_vehicles, current_green, ambulance_flag = state
    
    if action == 0:  # Keep current
        if current_green == 0:  # NS green
            return {
                "north": {"color": "green", "seconds_remaining": 15},
                "south": {"color": "green", "seconds_remaining": 15},
                "east": {"color": "red", "seconds_remaining": 15},
                "west": {"color": "red", "seconds_remaining": 15}
            }
        else:  # EW green
            return {
                "north": {"color": "red", "seconds_remaining": 15},
                "south": {"color": "red", "seconds_remaining": 15},
                "east": {"color": "green", "seconds_remaining": 15},
                "west": {"color": "green", "seconds_remaining": 15}
            }
    
    elif action == 1:  # Switch lane
        if current_green == 0:  # Switch to EW
            return {
                "north": {"color": "red", "seconds_remaining": 20},
                "south": {"color": "red", "seconds_remaining": 20},
                "east": {"color": "green", "seconds_remaining": 20},
                "west": {"color": "green", "seconds_remaining": 20}
            }
        else:  # Switch to NS
            return {
                "north": {"color": "green", "seconds_remaining": 20},
                "south": {"color": "green", "seconds_remaining": 20},
                "east": {"color": "red", "seconds_remaining": 20},
                "west": {"color": "red", "seconds_remaining": 20}
            }
    
    elif action == 2:  # Ambulance corridor
        if ambulance_flag:
            # Create green corridor for ambulance route
            return {
                "north": {"color": "green", "seconds_remaining": 10},
                "south": {"color": "green", "seconds_remaining": 10},
                "east": {"color": "green", "seconds_remaining": 10},
                "west": {"color": "green", "seconds_remaining": 10}
            }
        else:
            # Default to current state
            return _convert_rl_action_to_signals(0, state)
    
    # Fallback (should never reach here)
    return {
        "north": {"color": "red", "seconds_remaining": 30},
        "south": {"color": "red", "seconds_remaining": 30},
        "east": {"color": "red", "seconds_remaining": 30},
        "west": {"color": "red", "seconds_remaining": 30}
    }

def _get_action_reasoning(action: int, state: np.ndarray) -> str:
    """Get human-readable reasoning for RL action"""
    lane1_vehicles, lane2_vehicles, current_green, ambulance_flag = state
    
    if action == 0:
        return f"Keep current green lane (NS: {lane1_vehicles}, EW: {lane2_vehicles} vehicles)"
    elif action == 1:
        return f"Switch to lane with more vehicles (NS: {lane1_vehicles}, EW: {lane2_vehicles} vehicles)"
    elif action == 2:
        if ambulance_flag:
            return "Activate emergency green corridor for ambulance"
        else:
            return "Emergency corridor requested but no ambulance detected"
    
    # Fallback
    return "Unknown action"

def get_rl_decision_and_apply():
    """Get RL decision and apply it to traffic signals"""
    global rl_agent, rl_environment
    
    if not rl_agent or not rl_environment or not state["rl_enabled"] or not state["rl_auto_mode"]:
        return None
    
    try:
        # Convert current 4-way junction state to 2-lane RL state
        lane1_vehicles = state["vehicle_counts"]["north"] + state["vehicle_counts"]["south"]
        lane2_vehicles = state["vehicle_counts"]["east"] + state["vehicle_counts"]["west"]
        
        # Determine current green lane (0=NS, 1=EW)
        current_green = 0 if state["signals"]["north"]["color"] == "green" else 1
        ambulance_flag = 1 if state["ambulance_detected"] else 0
        
        current_state = np.array([lane1_vehicles, lane2_vehicles, current_green, ambulance_flag])
        
        # Get best action from RL agent
        action_info = rl_agent.get_best_action(current_state)
        action = action_info["action"]
        
        # Apply RL decision to traffic signals
        signal_timings = _convert_rl_action_to_signals(action, current_state)
        
        # Update signals with RL recommendations
        for direction in ["north", "south", "east", "west"]:
            state["signals"][direction]["color"] = signal_timings[direction]["color"]
            state["signals"][direction]["seconds_remaining"] = signal_timings[direction]["seconds_remaining"]
        
        # Update last decision timestamp
        state["last_rl_decision"] = int(time.time())
        
        print(f"🤖 RL Decision Applied: {action_info['action_name']} (confidence: {action_info['confidence']:.2f})")
        print(f"   NS: {lane1_vehicles} vehicles, EW: {lane2_vehicles} vehicles")
        print(f"   Reasoning: {_get_action_reasoning(action, current_state)}")
        
        return {
            "action": action,
            "action_name": action_info["action_name"],
            "confidence": action_info["confidence"],
            "reasoning": _get_action_reasoning(action, current_state),
            "applied_at": state["last_rl_decision"]
        }
        
    except Exception as e:
        print(f"❌ RL Decision Error: {e}")
        return None


if __name__ == "__main__":
    # Initialize camera manager
    camera_manager = get_camera_manager()
    
    # Try to start cameras automatically if configured
    if camera_manager.config.get("system", {}).get("auto_start", True):
        try:
            print("Attempting to start live cameras...")
            camera_manager.start_cameras()
            state["live_cameras"] = True
            print("✅ Live cameras started successfully")
        except Exception as e:
            print(f"⚠️ Could not start live cameras: {e}")
            print("🔄 Falling back to simulation mode")
            state["live_cameras"] = False
    
    # Start background threads
    threading.Thread(target=simulate_background, daemon=True).start()
    threading.Thread(target=signal_controller, daemon=True).start()
    
    print("🚦 Traffic Management System Starting...")
    print("📊 Dashboard: http://localhost:3000")
    print("🔧 API: http://localhost:5000")
    print("📷 Camera Status:", "LIVE" if state["live_cameras"] else "SIMULATION")
    
    app.run(host="0.0.0.0", port=5000, debug=True)
