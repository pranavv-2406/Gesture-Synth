import cv2
import mediapipe as mp
import time
import json
import base64
import math
import os
import traceback

from pathlib import Path
from datetime import datetime
from PySide6.QtCore import QThread, Signal
from mediapipe.tasks import python
from mediapipe.tasks.python import vision


BASE_DIR = Path(__file__).resolve().parent

LOG_DIR = Path(os.getenv("LOCALAPPDATA", str(Path.home()))) / "GestureSynth"
LOG_DIR.mkdir(parents=True, exist_ok=True)

LOG_FILE = LOG_DIR / "camera_debug.log"


def log(message):
    """Write diagnostic information to a persistent log file."""

    try:
        with open(LOG_FILE, "a", encoding="utf-8") as file:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")
            file.write(f"[{timestamp}] {message}\n")
            file.flush()
    except Exception:
        pass


class HandTracker(QThread):

    frame_ready = Signal(str)
    hand_data = Signal(str)
    status_changed = Signal(str)

    def __init__(self):

        super().__init__()

        self.running = False
        self.cap = None
        self.detector = None

        # Video recorder reference.
        # Connected later by main.py.
        self.recorder = None

        self.connections = [
            (0, 1), (1, 2), (2, 3), (3, 4),
            (0, 5), (5, 6), (6, 7), (7, 8),
            (5, 9), (9, 10), (10, 11), (11, 12),
            (9, 13), (13, 14), (14, 15), (15, 16),
            (13, 17), (17, 18), (18, 19), (19, 20),
            (0, 17)
        ]

    # --------------------------------------------------
    # RECORDER CONNECTION
    # --------------------------------------------------

    def set_recorder(self, recorder):

        self.recorder = recorder

        if recorder is None:
            log("Video recorder disconnected.")
        else:
            log("Video recorder connected to HandTracker.")

    def send_frame_to_recorder(self, frame):

        if self.recorder is None:
            return

        try:

            # Send a separate copy so the recorder can
            # process the frame independently.
            self.recorder.add_video_frame(frame.copy())

        except Exception:

            log("ERROR sending webcam frame to recorder:")
            log(traceback.format_exc())

    # --------------------------------------------------
    # FINGER DETECTION
    # --------------------------------------------------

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

            tip_distance = self.distance(wrist, hand[tip])
            joint_distance = self.distance(wrist, hand[pip])

            fingers[name] = tip_distance > joint_distance * 1.12

        thumb_tip = self.distance(hand[4], hand[5])
        thumb_joint = self.distance(hand[3], hand[5])

        fingers["thumb"] = thumb_tip > thumb_joint * 1.12

        return {
            "fingers": fingers,
            "finger_count": sum(fingers.values())
        }

    def detect_scale_degree(self, fingers):

        index = fingers["index"]
        middle = fingers["middle"]
        ring = fingers["ring"]
        pinky = fingers["pinky"]
        thumb = fingers["thumb"]

        if thumb and index and pinky and not middle and not ring:
            return "VII"

        if index and pinky and not middle and not ring and not thumb:
            return "VI"

        count = sum(fingers.values())

        if 1 <= count <= 5:
            return str(count)

        return None

    def detect_wrist_tilt(self, hand, handedness):

        wrist = hand[0]
        middle_mcp = hand[9]

        dx = middle_mcp.x - wrist.x
        dy = wrist.y - middle_mcp.y

        angle = math.degrees(math.atan2(dx, dy))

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

    # --------------------------------------------------
    # CAMERA DETECTION
    # --------------------------------------------------

    def find_camera(self):

        backends = [
            ("DirectShow", cv2.CAP_DSHOW),
            ("Media Foundation", cv2.CAP_MSMF),
            ("Automatic", cv2.CAP_ANY)
        ]

        log("========== CAMERA SCAN STARTED ==========")
        log(f"OpenCV version: {cv2.__version__}")
        log(f"Executable: {os.path.abspath(os.sys.executable)}")
        log(f"Application directory: {BASE_DIR}")

        try:

            build_info = cv2.getBuildInformation()

            log("OpenCV video I/O configuration:")

            for line in build_info.splitlines():

                if any(word in line.lower() for word in [
                    "video i/o", "directshow", "media foundation",
                    "msmf", "ffmpeg", "avfoundation", "gstreamer"
                ]):

                    log(line.strip())

        except Exception:

            log("Could not retrieve OpenCV build information.")
            log(traceback.format_exc())

        for backend_name, backend in backends:

            log(f"Testing backend: {backend_name}")

            for camera_index in range(10):

                if not self.running:

                    log("Camera scan stopped by application.")
                    return None

                log(
                    f"Attempting camera index {camera_index} "
                    f"using {backend_name}"
                )

                self.status_changed.emit(
                    f"Checking camera {camera_index}..."
                )

                cap = None

                try:

                    cap = cv2.VideoCapture(
                        camera_index,
                        backend
                    )

                    if not cap.isOpened():

                        log(
                            f"Camera {camera_index}: "
                            f"FAILED to open using {backend_name}"
                        )

                        cap.release()
                        continue

                    log(
                        f"Camera {camera_index}: "
                        f"OPENED using {backend_name}"
                    )

                    log(
                        f"Reported backend: {cap.getBackendName()}"
                    )

                    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
                    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

                    time.sleep(0.5)

                    for attempt in range(5):

                        if not self.running:

                            cap.release()
                            return None

                        success, frame = cap.read()

                        if (
                            success
                            and frame is not None
                            and frame.size > 0
                        ):

                            log(
                                f"SUCCESS: Camera {camera_index} "
                                f"returned a valid frame using "
                                f"{backend_name}"
                            )

                            log(f"Frame dimensions: {frame.shape}")

                            self.status_changed.emit(
                                f"Camera {camera_index} connected"
                            )

                            return cap

                        log(
                            f"Camera {camera_index}: "
                            f"Frame attempt {attempt + 1} failed"
                        )

                        time.sleep(0.2)

                    log(
                        f"Camera {camera_index} opened but "
                        f"could not return valid frames."
                    )

                    cap.release()

                except Exception:

                    log(
                        f"EXCEPTION while testing camera "
                        f"{camera_index} using {backend_name}:"
                    )

                    log(traceback.format_exc())

                    if cap:
                        cap.release()

        log("CAMERA SCAN FAILED: No working webcam found.")
        log("========== CAMERA SCAN FINISHED ==========")

        return None

    # --------------------------------------------------
    # MAIN CAMERA LOOP
    # --------------------------------------------------

    def run(self):

        self.running = True

        log("\n\n")
        log("########################################")
        log("GESTURE SYNTH CAMERA SESSION STARTED")
        log("########################################")

        try:

            model_path = BASE_DIR / "hand_landmarker.task"

            log(f"MediaPipe model path: {model_path}")
            log(f"Model exists: {model_path.exists()}")

            options = vision.HandLandmarkerOptions(
                base_options=python.BaseOptions(
                    model_asset_path=str(model_path)
                ),
                running_mode=vision.RunningMode.VIDEO,
                num_hands=2,
                min_hand_detection_confidence=0.6,
                min_hand_presence_confidence=0.6,
                min_tracking_confidence=0.6
            )

            log("Initializing MediaPipe HandLandmarker...")

            self.detector = vision.HandLandmarker.create_from_options(
                options
            )

            log("MediaPipe initialized successfully.")

            self.cap = self.find_camera()

            if self.cap is None:

                if self.running:

                    log("Camera initialization failed.")

                    self.status_changed.emit(
                        "Camera unavailable - see diagnostic log"
                    )

                return

            log("Camera successfully initialized.")
            self.status_changed.emit("Camera active")

            start_time = time.monotonic()
            last_timestamp = -1

            while self.running:

                success, frame = self.cap.read()

                if not success or frame is None:

                    time.sleep(0.01)
                    continue

                # Mirror webcam image.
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

                timestamp = max(timestamp, last_timestamp + 1)
                last_timestamp = timestamp

                results = self.detector.detect_for_video(
                    mp_image,
                    timestamp
                )

                detected_hands = []

                height, width, _ = frame.shape

                # --------------------------------------------------
                # HAND PROCESSING
                # --------------------------------------------------

                if results.hand_landmarks:

                    for index, hand in enumerate(results.hand_landmarks):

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

                                handedness = categories[0].category_name

                                if handedness == "Left":
                                    handedness = "Right"

                                elif handedness == "Right":
                                    handedness = "Left"

                        finger_data = self.detect_fingers(hand)

                        fingers = finger_data["fingers"]
                        finger_count = finger_data["finger_count"]

                        scale_degree = self.detect_scale_degree(fingers)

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

                        # Draw hand connections.
                        for start, end in self.connections:

                            cv2.line(
                                frame,
                                pixel_points[start],
                                pixel_points[end],
                                (120, 100, 255),
                                3
                            )

                        # Draw hand landmarks.
                        for point in pixel_points:

                            cv2.circle(
                                frame,
                                point,
                                6,
                                (255, 255, 255),
                                -1
                            )

                    self.status_changed.emit("Hand detected")

                else:

                    self.status_changed.emit("Searching for hands...")

                # --------------------------------------------------
                # SEND HAND DATA TO APPLICATION
                # --------------------------------------------------

                self.hand_data.emit(
                    json.dumps(detected_hands)
                )

                # --------------------------------------------------
                # SEND FRAME TO VIDEO RECORDER
                # --------------------------------------------------

                # This happens after landmark rendering, so the
                # saved video includes the detected hand overlays.
                self.send_frame_to_recorder(frame)

                # --------------------------------------------------
                # SEND FRAME TO APPLICATION UI
                # --------------------------------------------------

                success, buffer = cv2.imencode(".jpg", frame)

                if success:

                    encoded = base64.b64encode(
                        buffer
                    ).decode("utf-8")

                    self.frame_ready.emit(encoded)

        except Exception as error:

            log("FATAL ERROR IN HAND TRACKER:")
            log(str(error))
            log(traceback.format_exc())

            self.status_changed.emit(
                f"Error: {error}"
            )

        finally:

            log("Cleaning up camera and MediaPipe resources.")

            if self.cap:

                self.cap.release()
                self.cap = None

            if self.detector:

                self.detector.close()
                self.detector = None

            if self.running:

                self.status_changed.emit("Camera off")

            log("CAMERA SESSION ENDED.")

    # --------------------------------------------------
    # SHUTDOWN
    # --------------------------------------------------

    def stop(self):

        log("Stop requested.")

        self.running = False
        self.wait()