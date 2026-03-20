"""Main CCTV Face Detection Application."""

import logging
import os
import sys
import time
from datetime import datetime
from typing import Optional

import cv2

from config import CAMERA_INDEX, FRAME_WIDTH, FRAME_HEIGHT, IS_SMS_CONFIGURED
from face_detector import FaceDetector
from sms_notifier import SMSNotifier

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


class CCTVApp:
    def __init__(self):
        self.face_detector = FaceDetector()
        self.sms_notifier = SMSNotifier()
        self.camera: Optional[cv2.VideoCapture] = None
        self.running = False
        self.last_alert_time = 0
        logger.info("CCTV App initialized")

    def initialize_camera(self) -> bool:
        try:
            self.camera = cv2.VideoCapture(CAMERA_INDEX)
            if not self.camera.isOpened():
                logger.error("Could not open camera")
                return False
            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)
            logger.info("Camera initialized at %dx%d", FRAME_WIDTH, FRAME_HEIGHT)
            return True
        except Exception as e:
            logger.error("Camera error: %s", e)
            return False

    def add_known_face_interactive(self) -> None:
        name = input("Name for this face: ").strip()
        if not name:
            print("Name required")
            return
        print("Position face, press 'c' to capture, 'ESC' to cancel")
        while True:
            ret, frame = self.camera.read()
            if not ret:
                print("Capture failed")
                return
            cv2.putText(frame, f"Adding: {name}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            cv2.imshow("Add Face", frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord("c"):
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                if self.face_detector.add_known_face(rgb, name):
                    print(f"Added: {name}")
                else:
                    print("No face detected")
                break
            elif key == 27:
                break
        cv2.destroyWindow("Add Face")

    def run(self) -> None:
        if not self.initialize_camera():
            return
        logger.info("Starting CCTV...")
        self.running = True
        try:
            while self.running:
                ret, frame = self.camera.read()
                if not ret:
                    break
                processed, should_alert, unknown_count = self.face_detector.process_frame(frame)
                if should_alert and self.sms_notifier.can_send_sms():
                    if self.sms_notifier.send_unknown_face_alert(unknown_count):
                        self.last_alert_time = time.time()
                cv2.imshow("CCTV", processed)
                key = cv2.waitKey(1) & 0xFF
                if key == ord("q"):
                    break
                elif key == ord("a"):
                    self.add_known_face_interactive()
                elif key == ord("t"):
                    self.sms_notifier.send_test_sms()
        except KeyboardInterrupt:
            pass
        finally:
            self.cleanup()

    def cleanup(self) -> None:
        self.running = False
        if self.camera:
            self.camera.release()
        cv2.destroyAllWindows()
        logger.info("Done")


def main():
    print("=== CCTV Face Detection ===")
    if not IS_SMS_CONFIGURED:
        print("SMS not configured - alerts disabled")
    app = CCTVApp()
    app.run()


if __name__ == "__main__":
    main()
