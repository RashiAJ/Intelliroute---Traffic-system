from ultralytics import YOLO
import cv2

# Load YOLOv8 model
model = YOLO("yolov8n.pt")

# Open your traffic video
video_path = "traffic.mp4"  # change this to your video file name
cap = cv2.VideoCapture(video_path)

# Save output video
out = cv2.VideoWriter("output_count.avi",
                      cv2.VideoWriter_fourcc(*'XVID'),
                 
                      int(cap.get(cv2.CAP_PROP_FPS)),
                      (int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))))

while True:
    ret, frame = cap.read()
    if not ret:
        break

    # Run YOLO
    results = model(frame, imgsz=640, conf=0.4)
    boxes = results[0].boxes
    classes = boxes.cls.cpu().numpy() if boxes is not None else []

    # Count vehicles
    vehicle_classes = ["car", "motorcycle", "bus", "truck"]
    counts = {v: 0 for v in vehicle_classes}

    for c in classes:
        label = model.names[int(c)]
        if label in counts:
            counts[label] += 1

    # Draw detections
    annotated = results[0].plot()

    # Show counts on top
    y = 30
    for v, c in counts.items():
        cv2.putText(annotated, f"{v}: {c}", (20, y), cv2.FONT_HERSHEY_SIMPLEX,
                    0.9, (0, 255, 0), 2)
        y += 30

    out.write(annotated)

cap.release()
out.release()
print("Done! Output saved to output_count.avi")


from ultralytics import YOLO
import cv2

# -------------------------
# SETTINGS
USE_WEBCAM = True   # 👉 Change to True for live webcam, False for video file
VIDEO_PATH = "traffic.mp4"  # 👉 your traffic video name (same folder)
# -------------------------

# Load YOLOv8 model
model = YOLO("yolov8n.pt")

# Open source (video file or webcam)
if USE_WEBCAM:
    cap = cv2.VideoCapture(0)   # 0 = default webcam
else:
    cap = cv2.VideoCapture(VIDEO_PATH)

# Define output video (only when using video file)
if not USE_WEBCAM:
    out = cv2.VideoWriter("output_count.avi",
                          cv2.VideoWriter_fourcc(*'XVID'),
                          int(cap.get(cv2.CAP_PROP_FPS)),
                          (int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
                           int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))))
else:
    out = None

while True:
    ret, frame = cap.read()
    if not ret:
        break  # end of video

    # Run YOLO
    results = model(frame, imgsz=640, conf=0.4)
    boxes = results[0].boxes
    classes = boxes.cls.cpu().numpy() if boxes is not None else []

    # Count vehicles
    vehicle_classes = ["car", "motorcycle", "bus", "truck"]
    counts = {v: 0 for v in vehicle_classes}

    for c in classes:
        label = model.names[int(c)]
        if label in counts:
            counts[label] += 1

    # Draw detections
    annotated = results[0].plot()

    # Show counts on top
    y = 30
    for v, c in counts.items():
        cv2.putText(annotated, f"{v}: {c}", (20, y),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)
        y += 30

    # Save video if using file
    if out:
        out.write(annotated)

    # Show live window (press q to quit)
    cv2.imshow("YOLO Vehicle Count", annotated)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
if out:
    out.release()
cv2.destroyAllWindows()
print("✅ Done! Output saved (if video file used).")