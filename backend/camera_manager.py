"""
Camera Manager for Live Traffic Monitoring
Handles multiple camera sources and real-time vehicle detection
"""

import cv2
import threading
import time
from ultralytics import YOLO
import numpy as np
from shapely.geometry import Point, Polygon
from typing import Dict, List, Optional, Tuple
import json
import os

class CameraManager:
    def __init__(self, config_file: str = "camera_config.json"):
        self.config_file = config_file
        self.cameras = {}
        self.vehicle_counts = {"north": 0, "south": 0, "east": 0, "west": 0}
        self.running = False
        self.threads = {}
        self.latest_frame = None  # Store latest frame for video streaming
        
        # Load YOLO model
        print("Loading YOLO model...")
        self.model = YOLO("yolov8n.pt")
        
        # Vehicle classes to detect
        self.vehicle_classes = ["car", "motorcycle", "bus", "truck"]
        
        # Load camera configuration
        self.load_config()
        
    def load_config(self):
        """Load camera configuration from JSON file"""
        default_config = {
            "cameras": {
                "north": {
                    "source": 0,  # Webcam index or video file path
                    "roi": [[100, 50], [300, 50], [300, 200], [100, 200]],  # Polygon points
                    "enabled": True
                },
                "south": {
                    "source": 1,
                    "roi": [[100, 300], [300, 300], [300, 450], [100, 450]],
                    "enabled": True
                },
                "east": {
                    "source": 2,
                    "roi": [[300, 100], [500, 100], [500, 300], [300, 300]],
                    "enabled": True
                },
                "west": {
                    "source": 3,
                    "roi": [[50, 100], [200, 100], [200, 300], [50, 300]],
                    "enabled": True
                }
            },
            "detection": {
                "confidence": 0.4,
                "update_interval": 1.0,  # seconds
                "show_debug": False
            }
        }
        
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    self.config = json.load(f)
                print(f"Loaded camera configuration from {self.config_file}")
            except Exception as e:
                print(f"Error loading config: {e}. Using default configuration.")
                self.config = default_config
        else:
            self.config = default_config
            self.save_config()
            
    def save_config(self):
        """Save current configuration to JSON file"""
        try:
            with open(self.config_file, 'w') as f:
                json.dump(self.config, f, indent=2)
            print(f"Configuration saved to {self.config_file}")
        except Exception as e:
            print(f"Error saving config: {e}")
    
    def start_cameras(self):
        """Start all enabled cameras"""
        if self.running:
            print("Cameras already running")
            return
            
        self.running = True
        
        for direction, cam_config in self.config["cameras"].items():
            if cam_config["enabled"]:
                thread = threading.Thread(
                    target=self._camera_worker,
                    args=(direction, cam_config),
                    daemon=True
                )
                thread.start()
                self.threads[direction] = thread
                print(f"Started camera for {direction} direction")
        
        print("All cameras started successfully")
    
    def stop_cameras(self):
        """Stop all cameras"""
        self.running = False
        
        # Wait for all threads to finish
        for direction, thread in self.threads.items():
            thread.join(timeout=2.0)
            print(f"Stopped camera for {direction} direction")
        
        self.threads.clear()
        print("All cameras stopped")
    
    def _camera_worker(self, direction: str, config: dict):
        """Worker thread for individual camera"""
        source = config["source"]
        roi_points = config["roi"]
        
        # Create ROI polygon
        roi_polygon = Polygon(roi_points)
        
        # Open camera
        cap = cv2.VideoCapture(source)
        if not cap.isOpened():
            print(f"Error: Could not open camera {source} for {direction}")
            return
        
        # Set camera properties for better performance
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_FPS, 30)
        
        print(f"Camera {direction} opened successfully")
        
        last_update = time.time()
        update_interval = self.config["detection"]["update_interval"]
        
        while self.running:
            ret, frame = cap.read()
            if not ret:
                print(f"Error reading frame from {direction} camera")
                time.sleep(0.1)
                continue
            
            # Store the latest frame for video streaming
            self.latest_frame = frame.copy()
            
            current_time = time.time()
            
            # Run detection at specified intervals
            if current_time - last_update >= update_interval:
                count = self._detect_vehicles(frame, roi_polygon, direction)
                self.vehicle_counts[direction] = count
                last_update = current_time
                
                if self.config["detection"]["show_debug"]:
                    print(f"{direction}: {count} vehicles detected")
            
            # Show debug window if enabled
            if self.config["detection"]["show_debug"]:
                self._draw_debug_info(frame, roi_polygon, direction)
                cv2.imshow(f"Camera {direction}", frame)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
            
            time.sleep(0.033)  # ~30 FPS
        
        cap.release()
        if self.config["detection"]["show_debug"]:
            cv2.destroyWindow(f"Camera {direction}")
    
    def _detect_vehicles(self, frame: np.ndarray, roi_polygon: Polygon, direction: str) -> int:
        """Detect vehicles in frame within ROI"""
        try:
            # Run YOLO detection
            results = self.model(frame, imgsz=640, conf=self.config["detection"]["confidence"])
            
            if not results or len(results) == 0:
                return 0
            
            boxes = results[0].boxes
            if boxes is None or len(boxes) == 0:
                return 0
            
            # Get bounding boxes and classes
            xyxy = boxes.xyxy.cpu().numpy()
            classes = boxes.cls.cpu().numpy()
            
            vehicle_count = 0
            
            # Count vehicles within ROI
            for box, cls in zip(xyxy, classes):
                x1, y1, x2, y2 = map(int, box[:4])
                cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
                
                # Check if detection is a vehicle
                label = self.model.names[int(cls)]
                if label in self.vehicle_classes:
                    # Check if center point is within ROI
                    point = Point(cx, cy)
                    if roi_polygon.contains(point):
                        vehicle_count += 1
            
            return vehicle_count
            
        except Exception as e:
            print(f"Error in vehicle detection for {direction}: {e}")
            return 0
    
    def _draw_debug_info(self, frame: np.ndarray, roi_polygon: Polygon, direction: str):
        """Draw debug information on frame"""
        # Draw ROI polygon
        roi_points = np.array(roi_polygon.exterior.coords[:-1], np.int32)
        cv2.polylines(frame, [roi_points], True, (0, 255, 0), 2)
        
        # Draw vehicle count
        count = self.vehicle_counts[direction]
        cv2.putText(frame, f"{direction.upper()}: {count}", 
                   (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
    
    def get_vehicle_counts(self) -> Dict[str, int]:
        """Get current vehicle counts for all directions"""
        return self.vehicle_counts.copy()
    
    def update_camera_config(self, direction: str, config: dict):
        """Update configuration for a specific camera"""
        if direction in self.config["cameras"]:
            self.config["cameras"][direction].update(config)
            self.save_config()
            print(f"Updated configuration for {direction} camera")
        else:
            print(f"Camera {direction} not found in configuration")
    
    def test_camera(self, direction: str) -> bool:
        """Test if a camera is working"""
        if direction not in self.config["cameras"]:
            return False
        
        source = self.config["cameras"][direction]["source"]
        cap = cv2.VideoCapture(source)
        
        if not cap.isOpened():
            return False
        
        ret, frame = cap.read()
        cap.release()
        
        return ret and frame is not None

# Global camera manager instance
camera_manager = CameraManager()

def get_camera_manager() -> CameraManager:
    """Get the global camera manager instance"""
    return camera_manager
