import cv2
import mediapipe as mp
import time
import json
import base64
import math

from pathlib import Path
from PySide6.QtCore import QThread, Signal
from mediapipe.tasks import python
from mediapipe.tasks.python import vision


BASE_DIR = Path(__file__).resolve().parent


class HandTracker(QThread):

    frame_ready = Signal(str)
    hand_data = Signal(str)
    status_changed = Signal(str)

    def __init__(self):

        super().__init__()

        self.running = False
        self.cap = None
        self.detector = None

        self.connections = [
            (0, 1), (1, 2), (2, 3), (3, 4),
            (0, 5), (5, 6), (6, 7), (7, 8),
            (5, 9), (9, 10), (10, 11), (11, 12),
            (9, 13), (13, 14), (14, 15), (15, 16),
            (13, 17), (17, 18), (18, 19), (19, 20),
            (0, 17)
        ]

    @staticmethod
    def distance(a, b):

        return math.sqrt(
            (a.x - b.x) ** 2 +
            (a.y - b.y) ** 2
        )

    def detect_fingers(self, hand):

        wrist = hand[0]

        fingers = {}

        finger_joints = {
            "index": (8, 6),
            "middle": (12, 10),
            "ring": (16, 14),
            "pinky": (20, 18)
        }

        for name, (tip, pip) in finger_joints.items():

            tip_distance = self.distance(
                wrist,
                hand[tip]
            )

            joint_distance = self.distance(
                wrist,
                hand[pip]
            )

            fingers[name] = (
                tip_distance > joint_distance * 1.12
            )

        # Thumb extension relative to the index MCP.
        thumb_tip = self.distance(
            hand[4],
            hand[5]
        )

        thumb_joint = self.distance(
            hand[3],
            hand[5]
        )

        fingers["thumb"] = (
            thumb_tip > thumb_joint * 1.12
        )

        finger_count = sum(fingers.values())

        return {
            "fingers": fingers,
            "finger_count": finger_count
        }

    def detect_scale_degree(self, fingers):

        index = fingers["index"]
        middle = fingers["middle"]
        ring = fingers["ring"]
        pinky = fingers["pinky"]
        thumb = fingers["thumb"]

        # VII: Thumb + index + pinky.
        if (
            thumb and index and pinky
            and not middle and not ring
        ):

            return "VII"

        # VI: Index + pinky.
        if (
            index and pinky
            and not middle and not ring and not thumb
        ):

            return "VI"

        # I-V: One through five extended fingers.
        count = sum(fingers.values())

        if 1 <= count <= 5:

            return str(count)

        return None

    def detect_wrist_tilt(self, hand, handedness):

        wrist = hand[0]
        middle_mcp = hand[9]

        dx = middle_mcp.x - wrist.x
        dy = wrist.y - middle_mcp.y

        angle = math.degrees(
            math.atan2(dx, dy)
        )

        # The preview is mirrored.
        # For the physical left hand, inward is toward screen-left.
        if handedness == "Left":

            if angle < -15:

                mode = "major"

            elif angle > 15:

                mode = "minor"

            else:

                mode = "major"

        else:

            mode = "major"

        return {
            "angle": round(angle, 2),
            "mode": mode
        }

    def run(self):

        self.running = True

        try:

            model_path = str(
                BASE_DIR / "hand_landmarker.task"
            )

            options = vision.HandLandmarkerOptions(
                base_options=python.BaseOptions(
                    model_asset_path=model_path
                ),
                running_mode=vision.RunningMode.VIDEO,
                num_hands=2,
                min_hand_detection_confidence=0.6,
                min_hand_presence_confidence=0.6,
                min_tracking_confidence=0.6
            )

            self.detector = vision.HandLandmarker.create_from_options(
                options
            )

            self.cap = cv2.VideoCapture(
                0,
                cv2.CAP_DSHOW
            )

            if not self.cap.isOpened():

                self.status_changed.emit(
                    "Camera unavailable"
                )

                return

            self.status_changed.emit("Camera active")

            start_time = time.monotonic()
            last_timestamp = -1

            while self.running:

                success, frame = self.cap.read()

                if not success:
                    continue

                frame = cv2.flip(frame, 1)

                rgb = cv2.cvtColor(
                    frame,
                    cv2.COLOR_BGR2RGB
                )

                mp_image = mp.Image(
                    image_format=mp.ImageFormat.SRGB,
                    data=rgb
                )

                timestamp = int(
                    (time.monotonic() - start_time) * 1000
                )

                timestamp = max(
                    timestamp,
                    last_timestamp + 1
                )

                last_timestamp = timestamp

                results = self.detector.detect_for_video(
                    mp_image,
                    timestamp
                )

                detected_hands = []

                height, width, _ = frame.shape

                if results.hand_landmarks:

                    for index, hand in enumerate(
                        results.hand_landmarks
                    ):

                        points = []

                        for landmark in hand:

                            points.append({
                                "x": landmark.x,
                                "y": landmark.y,
                                "z": landmark.z
                            })

                        handedness = "Unknown"

                        if (
                            results.handedness
                            and index < len(results.handedness)
                        ):

                            categories = results.handedness[index]

                            if categories:

                                handedness = (
                                    categories[0].category_name
                                )

                                if handedness == "Left":
                                    handedness = "Right"

                                elif handedness == "Right":
                                    handedness = "Left"

                        finger_data = self.detect_fingers(hand)

                        fingers = finger_data["fingers"]

                        finger_count = finger_data["finger_count"]

                        scale_degree = self.detect_scale_degree(
                            fingers
                        )

                        wrist_data = self.detect_wrist_tilt(
                            hand,
                            handedness
                        )

                        detected_hands.append({

                            "handedness": handedness,

                            "landmarks": points,

                            "fingers": fingers,

                            "finger_count": finger_count,

                            "scale_degree": scale_degree,

                            "wrist_tilt": wrist_data["angle"],

                            "mode": wrist_data["mode"]

                        })

                        pixel_points = []

                        for landmark in hand:

                            x = int(landmark.x * width)
                            y = int(landmark.y * height)

                            pixel_points.append((x, y))

                        for start, end in self.connections:

                            cv2.line(
                                frame,
                                pixel_points[start],
                                pixel_points[end],
                                (120, 100, 255),
                                3
                            )

                        for point in pixel_points:

                            cv2.circle(
                                frame,
                                point,
                                6,
                                (255, 255, 255),
                                -1
                            )

                    self.status_changed.emit(
                        "Hand detected"
                    )

                else:

                    self.status_changed.emit(
                        "Searching for hands..."
                    )

                self.hand_data.emit(
                    json.dumps(detected_hands)
                )

                success, buffer = cv2.imencode(
                    ".jpg",
                    frame
                )

                if success:

                    encoded = base64.b64encode(
                        buffer
                    ).decode("utf-8")

                    self.frame_ready.emit(encoded)

        except Exception as error:

            self.status_changed.emit(
                f"Error: {error}"
            )

        finally:

            if self.cap:
                self.cap.release()

            if self.detector:
                self.detector.close()

            self.status_changed.emit("Camera off")

    def stop(self):

        self.running = False
        self.wait()