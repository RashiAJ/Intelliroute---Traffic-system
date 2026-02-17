# detect_and_count.py
from ultralytics import YOLO
import cv2
from shapely.geometry import Point, Polygon
import numpy as np

# --- SETTINGS ---
VIDEO = "synthetic_junction.mp4"   # put video in same folder
OUTPUT = "output_detect.avi"
CONFIDENCE = 0.35
SHOW_WINDOW = False    # set False if running on remote/headless machine
PRINT_EVERY = 5       # print counts to console every N frames

# --- Load model (will auto-download yolov8n if not present) ---
print("Loading model...")
model = YOLO("yolov8n.pt")

# --- Open video ---
cap = cv2.VideoCapture(VIDEO)
if not cap.isOpened():
    raise SystemExit(f"Could not open video file {VIDEO}. Make sure path is correct.")

W = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
H = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
FPS = cap.get(cv2.CAP_PROP_FPS) or 15
print(f"Video opened: {W}x{H} @ {FPS} fps")

# --- Define lane ROIs (polygons) ---
# These are for 960x540 synthetic video. If your video is different, we printed W,H above.
lane_top = Polygon([(400,0),(560,0),(560,270),(400,270)])
lane_bottom = Polygon([(400,H),(560,H),(560,270),(400,270)])
lane_left = Polygon([(0,200),(480,200),(480,340),(0,340)])
lane_right = Polygon([(W,200),(480,200),(480,340),(W,340)])
lanes = {"top": lane_top, "bottom": lane_bottom, "left": lane_left, "right": lane_right}

# --- Setup output writer ---
fourcc = cv2.VideoWriter_fourcc(*'XVID')
out = cv2.VideoWriter(OUTPUT, fourcc, FPS, (W, H))

frame_no = 0
print("Starting inference. Press 'q' to quit the window.")
while True:
    ret, frame = cap.read()
    if not ret:
        break
    frame_no += 1

    # Run YOLO detection
    results = model(frame, imgsz=640, conf=CONFIDENCE)
    r = results[0]
    boxes = r.boxes

    # Convert boxes & classes to numpy arrays safely
    xyxy = []
    cls = []
    if boxes is not None and len(boxes) > 0:
        xyxy = boxes.xyxy.cpu().numpy()    # shape: (N,4)
        cls = boxes.cls.cpu().numpy()      # shape: (N,)

    # Reset per-lane counts
    counts = {k: 0 for k in lanes.keys()}

    # Draw detections and count per-lane
    for b, c in zip(xyxy, cls):
        x1, y1, x2, y2 = map(int, b[:4])
        cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
        label = model.names[int(c)]
        cv2.rectangle(frame, (x1,y1), (x2,y2), (0,255,0), 2)
        cv2.putText(frame, label, (x1, y1-6), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0,255,0), 1)
        cv2.circle(frame, (cx,cy), 3, (0,0,255), -1)
        p = Point(cx, cy)
        for lane_name, poly in lanes.items():
            if poly.contains(p):
                counts[lane_name] += 1

    # Overlay counts on frame
    y = 25
    for lane_name, c in counts.items():
        cv2.putText(frame, f"{lane_name}: {c}", (10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2)
        y += 30

    # Draw ROI rectangles (visual aid)
    # Note: convert polygon to bounding box drawing for clarity
    cv2.rectangle(frame, (400,0), (560,270), (120,120,120), 1)  # top box visual
    cv2.rectangle(frame, (400,H-270), (560,H), (120,120,120), 1)  # bottom box visual
    cv2.rectangle(frame, (0,200), (480,340), (120,120,120), 1)  # left
    cv2.rectangle(frame, (480,200), (W,340), (120,120,120), 1)  # right

    out.write(frame)

    if SHOW_WINDOW:
        cv2.imshow("Detect & Count", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            print("User requested exit.")
            break

    if frame_no % PRINT_EVERY == 0:
        print(f"Frame {frame_no}: counts = {counts}")

cap.release()
out.release()
if SHOW_WINDOW:
    cv2.destroyAllWindows()
print(f"Finished. Output saved to {OUTPUT}")