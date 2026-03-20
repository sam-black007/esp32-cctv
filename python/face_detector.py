"""Face Detection and Recognition Module."""

import logging
import os
import pickle
import json
from datetime import datetime
from typing import Optional

import cv2
import face_recognition
import numpy as np

from config import (
    KNOWN_FACES_DIR, UNKNOWN_FACES_DIR, DATASET_DIR,
    KNOWN_FACES_FILE, PEOPLE_DATA_FILE, UNKNOWN_FACE_THRESHOLD,
    PROCESS_EVERY_N_FRAMES, DETECTION_SCALE, RECOGNITION_TOLERANCE,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FaceResult:
    def __init__(self, top: int, right: int, bottom: int, left: int, name: str, confidence: Optional[float] = None):
        self.top, self.right, self.bottom, self.left = top, right, bottom, left
        self.name, self.confidence = name, confidence

    @property
    def is_known(self) -> bool:
        return self.name not in ("Unknown", "No dataset")


class FaceDetector:
    def __init__(self):
        self.known_face_encodings: list = []
        self.known_face_names: list = []
        self.unknown_face_frames: int = 0
        self.frame_count: int = 0
        for d in [KNOWN_FACES_DIR, UNKNOWN_FACES_DIR, DATASET_DIR]:
            os.makedirs(d, exist_ok=True)
        self._load_known_faces()
        logger.info("FaceDetector ready with %d known faces", len(self.known_face_names))

    def _load_known_faces(self) -> None:
        try:
            if os.path.exists(KNOWN_FACES_FILE):
                with open(KNOWN_FACES_FILE, "rb") as f:
                    data = pickle.load(f)
                    self.known_face_encodings = data["encodings"]
                    self.known_face_names = data["names"]
            if os.path.exists(PEOPLE_DATA_FILE):
                with open(PEOPLE_DATA_FILE, "r") as f:
                    json.load(f)
        except Exception as e:
            logger.error("Load error: %s", e)

    def save_known_faces(self) -> None:
        try:
            with open(KNOWN_FACES_FILE, "wb") as f:
                pickle.dump({"encodings": self.known_face_encodings, "names": self.known_face_names}, f)
            with open(PEOPLE_DATA_FILE, "w") as f:
                json.dump({}, f)
        except Exception as e:
            logger.error("Save error: %s", e)

    def add_known_face(self, image, name: str) -> bool:
        try:
            encodings = face_recognition.face_encodings(image)
            if not encodings:
                return False
            self.known_face_encodings.append(encodings[0])
            self.known_face_names.append(name)
            cv2.imwrite(os.path.join(KNOWN_FACES_DIR, f"{name}.jpg"), cv2.cvtColor(image, cv2.COLOR_RGB2BGR))
            self.save_known_faces()
            logger.info("Added: %s", name)
            return True
        except Exception as e:
            logger.error("Add error: %s", e)
            return False

    def recognize_faces_in_frame(self, frame) -> tuple:
        self.frame_count += 1
        if self.frame_count % PROCESS_EVERY_N_FRAMES != 0:
            return frame, []

        try:
            small = cv2.resize(frame, (0, 0), fx=DETECTION_SCALE, fy=DETECTION_SCALE)
            rgb = small[:, :, ::-1]
            locs = face_recognition.face_locations(rgb, number_of_times_to_upsample=1, model="hog")
            encs = face_recognition.face_encodings(rgb, locs)

            results = []
            for (t, r, b, l), enc in zip(locs, encs):
                t, r, b, l = int(t/DETECTION_SCALE), int(r/DETECTION_SCALE), int(b/DETECTION_SCALE), int(l/DETECTION_SCALE)
                if self.known_face_encodings:
                    dists = face_recognition.face_distance(self.known_face_encodings, enc)
                    idx = int(np.argmin(dists))
                    if dists[idx] < RECOGNITION_TOLERANCE:
                        name = self.known_face_names[idx]
                        conf = (1.0 - dists[idx]) * 100
                    else:
                        name, conf = "Unknown", None
                else:
                    name, conf = "No dataset", None
                results.append(FaceResult(t, r, b, l, name, conf))

            annotated = frame.copy()
            for res in results:
                color = (50, 200, 50) if res.is_known else (50, 50, 200)
                label = f"{res.name} ({res.confidence:.0f}%)" if res.is_known and res.confidence else res.name
                cv2.rectangle(annotated, (res.left, res.top), (res.right, res.bottom), color, 2)
                cv2.putText(annotated, label, (res.left, max(0, res.top - 10)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 1)
            return annotated, results
        except Exception as e:
            logger.error("Recognition error: %s", e)
            return frame, []

    def process_frame(self, frame) -> tuple:
        processed, results = self.recognize_faces_in_frame(frame)
        unknown = sum(1 for r in results if r.name == "Unknown")
        if unknown > 0:
            self.unknown_face_frames += 1
        else:
            self.unknown_face_frames = 0
        should_alert = unknown > 0 and self.unknown_face_frames >= UNKNOWN_FACE_THRESHOLD
        return processed, should_alert, unknown
