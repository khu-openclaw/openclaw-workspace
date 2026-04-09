#!/usr/bin/env python3
"""
Camera Agent - Production Integration Code

A single physical camera agent that connects to MQTT, receives task assignments,
executes skills (capture_image, detect_red_object, capture_and_detect), and
publishes results back to the broker.

Generated from AAS snapshot: camera_aas_snapshot.json
Agent ID: camera-agent-b
"""

import os
import sys
import json
import time
import cv2
import numpy as np
import paho.mqtt.client as mqtt
from typing import Optional, Dict, Any, Tuple

# =============================================================================
# CONFIGURATION (from AAS snapshot)
# =============================================================================

BROKER_HOST = "163.180.121.59"
BROKER_PORT = 1883
AGENT_ID = "camera-agent-b"

TASK_TOPIC = "factory/tasks/assign/camera-agent-b"
RESULT_TOPIC = "factory/tasks/result/camera-agent-b"
STATUS_TOPIC = "factory/agents/camera-agent-b/status"
HEARTBEAT_TOPIC = "factory/agents/camera-agent-b/heartbeat"

DEFAULT_CAMERA_INDEX = 0
CAPTURES_DIR = "/home/khu/.openclaw/workspace/camera_codegen_test/generated/captures"

# =============================================================================
# GLOBAL STATE
# =============================================================================

mqtt_client: Optional[mqtt.Client] = None
last_heartbeat = 0
agent_running = True


# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

def ensure_capture_dir():
    """Create captures directory if it doesn't exist."""
    os.makedirs(CAPTURES_DIR, exist_ok=True)


def generate_timestamped_filename() -> str:
    """Generate a timestamped filename for captured images."""
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    return f"capture_{timestamp}.jpg"


def publish_status(status: str, message: str = ""):
    """Publish agent status to the status topic."""
    global mqtt_client
    if mqtt_client:
        status_payload = {
            "agentId": AGENT_ID,
            "status": status,
            "timestamp": time.time(),
            "message": message
        }
        mqtt_client.publish(STATUS_TOPIC, json.dumps(status_payload))


def publish_heartbeat():
    """Publish heartbeat message."""
    global mqtt_client, last_heartbeat
    if mqtt_client:
        heartbeat_payload = {
            "agentId": AGENT_ID,
            "timestamp": time.time(),
            "alive": True
        }
        mqtt_client.publish(HEARTBEAT_TOPIC, json.dumps(heartbeat_payload))
        last_heartbeat = time.time()


def publish_result(task_id: str, skill_id: str, status: str, result: Dict[str, Any]):
    """Publish execution result to the result topic."""
    global mqtt_client
    if mqtt_client:
        result_payload = {
            "taskId": task_id,
            "agentId": AGENT_ID,
            "skillId": skill_id,
            "status": status,
            "result": result,
            "timestamp": time.time()
        }
        mqtt_client.publish(RESULT_TOPIC, json.dumps(result_payload))


# =============================================================================
# SKILL IMPLEMENTATIONS
# =============================================================================

def capture_image(camera_index: int = 0, output_dir: str = CAPTURES_DIR, **kwargs) -> Dict[str, Any]:
    """
    Capture one image from local camera and save to disk.
    
    Args:
        camera_index: Camera device index (default 0 for laptop webcam)
        output_dir: Directory to save the captured image
    
    Returns:
        Dict containing imagePath of the saved image
    """
    # 통신 시 'cameraIndex'나 'outputDir'처럼 대문자가 섞여 들어오면 안전하게 변환해서 받음
    camera_index = kwargs.get('cameraIndex', camera_index)
    output_dir = kwargs.get('outputDir', output_dir)

    ensure_capture_dir()
    
    # Try to open camera
    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        raise RuntimeError(f"Failed to open camera at index {camera_index}")
    
    try:
        # Give camera a moment to initialize
        time.sleep(0.1)
        
        # Capture frame
        ret, frame = cap.read()
        if not ret:
            raise RuntimeError("Failed to read frame from camera")
        
        # Generate filename and save
        filename = generate_timestamped_filename()
        filepath = os.path.join(output_dir, filename)
        
        success = cv2.imwrite(filepath, frame)
        if not success:
            raise RuntimeError(f"Failed to save image to {filepath}")
        
        return {"imagePath": filepath}
    
    finally:
        cap.release()


def detect_red_object(image_path: str= "", **kwargs) -> Dict[str, Any]:
    """
    Detect the largest red object in an image and return center coordinates.
    
    Args:
        image_path: Path to the image file
    
    Returns:
        Dict containing:
            - detected: bool (True if red object found)
            - centerX: int (x coordinate of center, -1 if not detected)
            - centerY: int (y coordinate of center, -1 if not detected)
            - bbox: list[int] (bounding box [x, y, width, height], empty if not detected)
    """
    # 통신 시 'imagePath'로 들어올 경우를 대비
    image_path = kwargs.get('imagePath', image_path)
    
    if not image_path:
        raise ValueError("image_path is required")

    # Read image
    image = cv2.imread(image_path)
    if image is None:
        raise RuntimeError(f"Failed to read image from {image_path}")
    
    # Convert to HSV color space
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    
    # Define range of red colors in HSV
    # Red can wrap around 0 in HSV, so we need two ranges
    lower_red1 = np.array([0, 70, 50])
    upper_red1 = np.array([10, 255, 255])
    lower_red2 = np.array([170, 70, 50])
    upper_red2 = np.array([180, 255, 255])
    
    # Create masks for both red ranges
    mask1 = cv2.inRange(hsv, lower_red1, upper_red1)
    mask2 = cv2.inRange(hsv, lower_red2, upper_red2)
    mask = cv2.bitwise_or(mask1, mask2)
    
    # Find contours
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    if not contours:
        return {
            "detected": False,
            "centerX": -1,
            "centerY": -1,
            "bbox": []
        }
    
    # Find the largest contour by area
    largest_contour = max(contours, key=cv2.contourArea)
    area = cv2.contourArea(largest_contour)
    
    # Filter small noise (minimum area threshold)
    if area < 500:  # Adjust threshold as needed
        return {
            "detected": False,
            "centerX": -1,
            "centerY": -1,
            "bbox": []
        }
    
    # Get bounding box
    x, y, w, h = cv2.boundingRect(largest_contour)
    
    # Calculate center
    center_x = x + w // 2
    center_y = y + h // 2
    
    return {
        "detected": True,
        "centerX": center_x,
        "centerY": center_y,
        "bbox": [x, y, w, h]
    }


def capture_and_detect(camera_index: int = 0, output_dir: str = CAPTURES_DIR, **kwargs) -> Dict[str, Any]:
    """
    Capture an image and immediately detect the largest red object.
    
    Args:
        camera_index: Camera device index (default 0 for laptop webcam)
        output_dir: Directory to save the captured image
    
    Returns:
        Dict containing:
            - imagePath: str (path to saved image)
            - detected: bool
            - centerX: int
            - centerY: int
            - bbox: list[int]
    """

    # 안전장치 적용
    camera_index = kwargs.get('cameraIndex', camera_index)
    output_dir = kwargs.get('outputDir', output_dir)

    # Capture image
    capture_result = capture_image(camera_index, output_dir)
    image_path = capture_result["imagePath"]
    
    # Detect red object
    detection_result = detect_red_object(image_path)
    
    # Combine results
    return {
        "imagePath": image_path,
        "detected": detection_result["detected"],
        "centerX": detection_result["centerX"],
        "centerY": detection_result["centerY"],
        "bbox": detection_result["bbox"]
    }


# =============================================================================
# SKILL MAP - Maps skillId to function
# =============================================================================

SKILL_MAP: Dict[str, callable] = {
    "capture_image": capture_image,
    "detect_red_object": detect_red_object,
    "capture_and_detect": capture_and_detect
}


# =============================================================================
# MQTT CALLBACKS
# =============================================================================

def on_connect(client: mqtt.Client, userdata: Any, flags: Dict, rc: int):
    """Called when client connects to broker."""
    if rc == 0:
        print(f"[MQTT] Connected to broker {BROKER_HOST}:{BROKER_PORT}")
        # Subscribe to task topic
        client.subscribe(TASK_TOPIC)
        print(f"[MQTT] Subscribed to task topic: {TASK_TOPIC}")
        # Publish initial status
        publish_status("ONLINE", "Agent started and ready")
        # Send initial heartbeat
        publish_heartbeat()
    else:
        print(f"[MQTT] Connection failed with code: {rc}")
        publish_status("OFFLINE", f"Connection failed: {rc}")


def on_disconnect(client: mqtt.Client, userdata: Any, rc: int):
    """Called when client disconnects from broker."""
    print(f"[MQTT] Disconnected from broker")
    publish_status("OFFLINE", "Disconnected from broker")


def on_message(client: mqtt.Client, userdata: Any, msg: mqtt.MQTTMessage):
    """Called when a message is received on subscribed topics."""
    global mqtt_client
    
    try:
        payload = json.loads(msg.payload.decode('utf-8'))
        task_id = payload.get("taskId")
        skill_id = payload.get("skillId")
        params = payload.get("params", {})
        
        print(f"[TASK] Received task: taskId={task_id}, skillId={skill_id}")
        
        # Check if skill is supported
        if skill_id not in SKILL_MAP:
            error_msg = f"Unknown skill: {skill_id}"
            print(f"[ERROR] {error_msg}")
            publish_result(task_id, skill_id, "FAILED", {"error": error_msg})
            return
        
        # Execute the skill
        skill_function = SKILL_MAP[skill_id]
        publish_status("BUSY", f"Executing {skill_id}")
        
        try:
            result = skill_function(**params)
            publish_result(task_id, skill_id, "SUCCESS", result)
            print(f"[RESULT] Task {task_id} completed successfully")
        except Exception as e:
            error_msg = str(e)
            print(f"[ERROR] Task {task_id} failed: {error_msg}")
            publish_result(task_id, skill_id, "FAILED", {"error": error_msg})
        
        publish_status("ONLINE", "Ready for next task")
        
    except json.JSONDecodeError as e:
        print(f"[ERROR] Invalid JSON in task message: {e}")
    except Exception as e:
        print(f"[ERROR] Unexpected error processing task: {e}")
        publish_status("ERROR", str(e))


# =============================================================================
# MAIN ENTRY POINT
# =============================================================================

def main():
    """Main entry point for the camera agent."""
    global mqtt_client, agent_running
    
    print("=" * 60)
    print("Camera Agent Starting...")
    print(f"Agent ID: {AGENT_ID}")
    print(f"Broker: {BROKER_HOST}:{BROKER_PORT}")
    print(f"Task Topic: {TASK_TOPIC}")
    print(f"Result Topic: {RESULT_TOPIC}")
    print(f"Captures Directory: {CAPTURES_DIR}")
    print("=" * 60)
    
    # Ensure captures directory exists
    ensure_capture_dir()
    
    # Create MQTT client
    mqtt_client = mqtt.Client(client_id=AGENT_ID)
    mqtt_client.on_connect = on_connect
    mqtt_client.on_disconnect = on_disconnect
    mqtt_client.on_message = on_message
    
    # Connect to broker
    try:
        mqtt_client.connect(BROKER_HOST, BROKER_PORT, keepalive=60)
        mqtt_client.loop_start()
    except Exception as e:
        print(f"[FATAL] Failed to connect to MQTT broker: {e}")
        sys.exit(1)
    
    print("[INFO] Agent running. Press Ctrl+C to stop.")
    
    # Keep running until interrupted
    try:
        while agent_running:
            time.sleep(1)
            # Periodic heartbeat (every 10 seconds)
            if time.time() - last_heartbeat > 10:
                publish_heartbeat()
    except KeyboardInterrupt:
        print("\n[INFO] Shutting down...")
    finally:
        publish_status("OFFLINE", "Agent stopped")
        mqtt_client.loop_stop()
        mqtt_client.disconnect()
        print("[INFO] Agent stopped.")


if __name__ == "__main__":
    main()
