#!/usr/bin/env python3
"""
Generated camera agent from runtime contract.
This file is meant to be filled from template placeholders.
"""

import os
import sys
import json
import time
from typing import Optional, Dict, Any

import cv2
import numpy as np
import paho.mqtt.client as mqtt

BROKER_HOST = "{{BROKER_HOST}}"
BROKER_PORT = {{BROKER_PORT}}

AGENT_ID = "{{AGENT_ID}}"
ASSET_ID = "{{ASSET_ID}}"
ASSET_TYPE = "{{ASSET_TYPE}}"

TASK_TOPIC = "{{TASK_TOPIC}}"
RESULT_TOPIC = "{{RESULT_TOPIC}}"
STATUS_TOPIC = "{{STATUS_TOPIC}}"
HEARTBEAT_TOPIC = "{{HEARTBEAT_TOPIC}}"

DEFAULT_CAMERA_INDEX = {{DEFAULT_CAMERA_INDEX}}
CAPTURES_DIR = "{{CAPTURES_DIR}}"

mqtt_client: Optional[mqtt.Client] = None
last_heartbeat = 0
agent_running = True


def ensure_capture_dir(output_dir: str):
    os.makedirs(output_dir, exist_ok=True)


def generate_timestamped_filename() -> str:
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    return f"capture_{timestamp}.jpg"


def publish_status(state: str, availability: str = "AVAILABLE", detail: Optional[Dict[str, Any]] = None):
    global mqtt_client
    if mqtt_client:
        payload = {
            "agentId": AGENT_ID,
            "assetId": ASSET_ID,
            "assetType": ASSET_TYPE,
            "timestamp": time.time(),
            "state": state,
            "availability": availability,
            "detail": detail or {}
        }
        mqtt_client.publish(STATUS_TOPIC, json.dumps(payload))


def publish_heartbeat():
    global mqtt_client, last_heartbeat
    if mqtt_client:
        payload = {
            "agentId": AGENT_ID,
            "assetId": ASSET_ID,
            "assetType": ASSET_TYPE,
            "timestamp": time.time(),
            "alive": True
        }
        mqtt_client.publish(HEARTBEAT_TOPIC, json.dumps(payload))
        last_heartbeat = time.time()


def publish_result(task_id: str, skill_id: str, status: str, result: Dict[str, Any]):
    global mqtt_client
    if mqtt_client:
        payload = {
            "taskId": task_id,
            "agentId": AGENT_ID,
            "assetId": ASSET_ID,
            "skillId": skill_id,
            "status": status,
            "result": result,
            "timestamp": time.time()
        }
        mqtt_client.publish(RESULT_TOPIC, json.dumps(payload))


def capture_image(cameraIndex: int = DEFAULT_CAMERA_INDEX, outputDir: str = CAPTURES_DIR) -> Dict[str, Any]:
    ensure_capture_dir(outputDir)
    cap = cv2.VideoCapture(cameraIndex)
    if not cap.isOpened():
        raise RuntimeError(f"Failed to open camera index {cameraIndex}")

    try:
        time.sleep(0.1)
        ret, frame = cap.read()
        if not ret:
            raise RuntimeError("Failed to read frame from camera")

        filename = generate_timestamped_filename()
        image_path = os.path.join(outputDir, filename)

        ok = cv2.imwrite(image_path, frame)
        if not ok:
            raise RuntimeError(f"Failed to save image to {image_path}")

        return {"imagePath": image_path}
    finally:
        cap.release()


def detect_red_object(imagePath: str) -> Dict[str, Any]:
    image = cv2.imread(imagePath)
    if image is None:
        raise RuntimeError(f"Failed to read image: {imagePath}")

    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)

    lower_red1 = np.array([0, 70, 50])
    upper_red1 = np.array([10, 255, 255])
    lower_red2 = np.array([170, 70, 50])
    upper_red2 = np.array([180, 255, 255])

    mask1 = cv2.inRange(hsv, lower_red1, upper_red1)
    mask2 = cv2.inRange(hsv, lower_red2, upper_red2)
    mask = cv2.bitwise_or(mask1, mask2)

    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    if not contours:
        return {"detected": False, "centerX": -1, "centerY": -1, "bbox": []}

    largest = max(contours, key=cv2.contourArea)
    area = cv2.contourArea(largest)
    if area < 500:
        return {"detected": False, "centerX": -1, "centerY": -1, "bbox": []}

    x, y, w, h = cv2.boundingRect(largest)
    center_x = x + w // 2
    center_y = y + h // 2

    return {
        "detected": True,
        "centerX": center_x,
        "centerY": center_y,
        "bbox": [x, y, w, h]
    }


def capture_and_detect(cameraIndex: int = DEFAULT_CAMERA_INDEX, outputDir: str = CAPTURES_DIR) -> Dict[str, Any]:
    captured = capture_image(cameraIndex=cameraIndex, outputDir=outputDir)
    detected = detect_red_object(captured["imagePath"])
    return {**captured, **detected}


SKILL_MAP = {
{{SKILL_MAP_BLOCK}}
}


def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print(f"[MQTT] Connected to {BROKER_HOST}:{BROKER_PORT}")
        client.subscribe(TASK_TOPIC)
        publish_status("ONLINE", "AVAILABLE", {"message": "ready"})
        publish_heartbeat()
    else:
        print(f"[MQTT] Connection failed: {rc}")


def on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode("utf-8"))
        task_id = payload.get("taskId")
        skill_id = payload.get("skillId")
        params = payload.get("params", {})

        if skill_id not in SKILL_MAP:
            publish_result(task_id, skill_id, "FAILED", {"error": f"Unknown skill: {skill_id}"})
            return

        publish_status("RUNNING", "BUSY", {"taskId": task_id, "skillId": skill_id})
        result = SKILL_MAP[skill_id](**params)
        publish_result(task_id, skill_id, "SUCCESS", result)
        publish_status("ONLINE", "AVAILABLE", {"lastTaskId": task_id})

    except Exception as e:
        task_id = payload.get("taskId") if "payload" in locals() and isinstance(payload, dict) else None
        skill_id = payload.get("skillId") if "payload" in locals() and isinstance(payload, dict) else None
        publish_result(task_id, skill_id, "FAILED", {"error": str(e)})
        publish_status("ERROR", "AVAILABLE", {"error": str(e)})


def main():
    global mqtt_client, agent_running

    ensure_capture_dir(CAPTURES_DIR)

    mqtt_client = mqtt.Client(client_id=AGENT_ID)
    mqtt_client.on_connect = on_connect
    mqtt_client.on_message = on_message

    try:
        mqtt_client.connect(BROKER_HOST, BROKER_PORT, keepalive=60)
        mqtt_client.loop_start()
    except Exception as e:
        print(f"[FATAL] Failed to connect to broker: {e}")
        sys.exit(1)

    print(f"[INFO] {AGENT_ID} running")

    try:
        while agent_running:
            time.sleep(1)
            if time.time() - last_heartbeat > 10:
                publish_heartbeat()
    except KeyboardInterrupt:
        print("[INFO] stopping")
    finally:
        try:
            publish_status("OFFLINE", "UNAVAILABLE", {"message": "stopping"})
        except Exception:
            pass
        mqtt_client.loop_stop()
        mqtt_client.disconnect()


if __name__ == "__main__":
    main()