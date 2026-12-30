import os
import cv2
import wave
import time
import queue
import tempfile
import threading
import subprocess

import numpy as np

from pathlib import Path


# --------------------------------------------------
# RECORDING CONFIGURATION
# --------------------------------------------------

VIDEO_WIDTH = 1280
VIDEO_HEIGHT = 720

VIDEO_FPS = 30

AUDIO_SAMPLE_RATE = 44100
AUDIO_CHANNELS = 1
AUDIO_SAMPLE_WIDTH = 2

VIDEO_QUEUE_SIZE = 90
AUDIO_QUEUE_SIZE = 256


# --------------------------------------------------
# AUDIO / VIDEO RECORDER
# --------------------------------------------------

class AVRecorder:

    def __init__(self):

        self.recordings_dir = (
            Path.home()
            / "Videos"
            / "Gesture Synth"
            / "Recordings"
        )

        self.recordings_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        self.active = False
        self.paused = False

        self.lock = threading.RLock()

        self.video_queue = queue.Queue(
            maxsize=VIDEO_QUEUE_SIZE
        )

        self.audio_queue = queue.Queue(
            maxsize=AUDIO_QUEUE_SIZE
        )

        self.video_thread = None
        self.audio_thread = None

        self.video_writer = None

        self.temp_directory = None
        self.temp_video = None
        self.temp_audio = None

        self.output_file = None

        self.video_error = None
        self.audio_error = None

        # Recording timeline.
        self.start_time = None
        self.pause_started = None
        self.total_paused_time = 0.0

        # Audio sample count.
        self.audio_samples_written = 0

        # Last video frame.
        self.last_frame = None

    # --------------------------------------------------
    # TIMELINE
    # --------------------------------------------------

    def _get_elapsed_time(self):

        with self.lock:

            if self.start_time is None:
                return 0.0

            current_time = time.monotonic()

            if self.paused and self.pause_started is not None:
                current_time = self.pause_started

            elapsed = (
                current_time
                - self.start_time
                - self.total_paused_time
            )

            return max(0.0, elapsed)

    # --------------------------------------------------
    # FILE MANAGEMENT
    # --------------------------------------------------

    def get_next_filename(self):

        number = 1

        while True:

            filename = f"Recording_{number:03d}.mp4"

            filepath = self.recordings_dir / filename

            if not filepath.exists():
                return filepath

            number += 1

    # --------------------------------------------------
    # START RECORDING
    # --------------------------------------------------

    def start(self):

        with self.lock:

            if self.active:
                raise RuntimeError(
                    "A recording is already active."
                )

            self.temp_directory = tempfile.TemporaryDirectory(
                prefix="gesture_synth_"
            )

            temp_path = Path(
                self.temp_directory.name
            )

            self.temp_video = temp_path / "video.mp4"
            self.temp_audio = temp_path / "audio.wav"

            self.output_file = self.get_next_filename()

            self.video_error = None
            self.audio_error = None

            self.audio_samples_written = 0
            self.last_frame = None

            self.video_queue = queue.Queue(
                maxsize=VIDEO_QUEUE_SIZE
            )

            self.audio_queue = queue.Queue(
                maxsize=AUDIO_QUEUE_SIZE
            )

            self.video_writer = cv2.VideoWriter(
                str(self.temp_video),
                cv2.VideoWriter_fourcc(*"mp4v"),
                VIDEO_FPS,
                (VIDEO_WIDTH, VIDEO_HEIGHT)
            )

            if not self.video_writer.isOpened():

                self.video_writer.release()
                self.video_writer = None

                self.temp_directory.cleanup()
                self.temp_directory = None

                raise RuntimeError(
                    "Could not initialize video encoder."
                )

            self.start_time = time.monotonic()
            self.pause_started = None
            self.total_paused_time = 0.0

            self.active = True
            self.paused = False

            self.video_thread = threading.Thread(
                target=self._video_worker,
                daemon=True
            )

            self.audio_thread = threading.Thread(
                target=self._audio_worker,
                daemon=True
            )

            self.video_thread.start()
            self.audio_thread.start()

        print("Audio/video recording started.")

        return "Recording started."

    # --------------------------------------------------
    # VIDEO CAPTURE
    # --------------------------------------------------

    def add_video_frame(self, frame):

        if frame is None:
            return

        with self.lock:

            if not self.active or self.paused:
                return

            timestamp = self._get_elapsed_time()

        try:

            frame_copy = frame.copy()

            if (
                frame_copy.shape[1] != VIDEO_WIDTH
                or frame_copy.shape[0] != VIDEO_HEIGHT
            ):

                frame_copy = cv2.resize(
                    frame_copy,
                    (VIDEO_WIDTH, VIDEO_HEIGHT),
                    interpolation=cv2.INTER_AREA
                )

            item = (timestamp, frame_copy)

            try:

                self.video_queue.put_nowait(item)

            except queue.Full:

                # Discard the oldest queued frame.
                # Timestamps allow the worker to preserve
                # the correct playback timing.
                try:
                    self.video_queue.get_nowait()
                except queue.Empty:
                    pass

                try:
                    self.video_queue.put_nowait(item)
                except queue.Full:
                    pass

        except Exception as error:

            with self.lock:
                self.video_error = str(error)

    # --------------------------------------------------
    # VIDEO WORKER
    # --------------------------------------------------

    def _video_worker(self):

        frame_interval = 1.0 / VIDEO_FPS

        current_frame_index = 0
        last_frame = None

        try:

            while True:

                item = self.video_queue.get()

                if item is None:
                    break

                timestamp, frame = item

                target_frame_index = int(
                    timestamp * VIDEO_FPS
                )

                # Never move backwards in the video timeline.
                target_frame_index = max(
                    target_frame_index,
                    current_frame_index
                )

                # Fill missing frames using the previous image.
                if last_frame is not None:

                    while current_frame_index < target_frame_index:

                        self.video_writer.write(last_frame)

                        current_frame_index += 1

                # Write the newly received frame.
                self.video_writer.write(frame)

                last_frame = frame
                current_frame_index += 1

            # Obtain the actual audio duration.
            audio_duration = (
                self.audio_samples_written
                / AUDIO_SAMPLE_RATE
            )

            target_total_frames = int(
                np.ceil(audio_duration * VIDEO_FPS)
            )

            # Extend the last video frame to cover the
            # complete audio duration.
            if last_frame is not None:

                while current_frame_index < target_total_frames:

                    self.video_writer.write(last_frame)

                    current_frame_index += 1

        except Exception as error:

            with self.lock:
                self.video_error = str(error)

        finally:

            if self.video_writer is not None:

                self.video_writer.release()
                self.video_writer = None

    # --------------------------------------------------
    # AUDIO CAPTURE
    # --------------------------------------------------

    def add_audio_samples(self, samples):

        with self.lock:

            if not self.active or self.paused:
                return

        try:

            audio_copy = np.asarray(
                samples,
                dtype=np.float32
            ).copy()

            if audio_copy.ndim != 1:
                audio_copy = audio_copy.reshape(-1)

            self.audio_queue.put_nowait(audio_copy)

        except queue.Full:

            # Never block the real-time audio callback.
            # Report an error instead of silently creating
            # a recording with missing audio.
            with self.lock:

                self.audio_error = (
                    "Audio processing fell behind. "
                    "The audio recording queue became full."
                )

        except Exception as error:

            with self.lock:
                self.audio_error = str(error)

    # --------------------------------------------------
    # AUDIO WORKER
    # --------------------------------------------------

    def _audio_worker(self):

        try:

            with wave.open(
                str(self.temp_audio),
                "wb"
            ) as audio_file:

                audio_file.setnchannels(
                    AUDIO_CHANNELS
                )

                audio_file.setsampwidth(
                    AUDIO_SAMPLE_WIDTH
                )

                audio_file.setframerate(
                    AUDIO_SAMPLE_RATE
                )

                while True:

                    samples = self.audio_queue.get()

                    if samples is None:
                        break

                    pcm_audio = (
                        np.clip(
                            samples,
                            -1.0,
                            1.0
                        )
                        * 32767
                    ).astype(np.int16)

                    audio_file.writeframesraw(
                        pcm_audio.tobytes()
                    )

                    self.audio_samples_written += len(
                        pcm_audio
                    )

        except Exception as error:

            with self.lock:
                self.audio_error = str(error)

    # --------------------------------------------------
    # PAUSE RECORDING
    # --------------------------------------------------

    def pause(self):

        with self.lock:

            if not self.active:
                raise RuntimeError(
                    "There is no active recording."
                )

            if self.paused:
                return "Recording is already paused."

            self.paused = True
            self.pause_started = time.monotonic()

        print("Recording paused.")

        return "Recording paused."

    # --------------------------------------------------
    # RESUME RECORDING
    # --------------------------------------------------

    def resume(self):

        with self.lock:

            if not self.active:
                raise RuntimeError(
                    "There is no active recording."
                )

            if not self.paused:
                return "Recording is already running."

            if self.pause_started is not None:

                self.total_paused_time += (
                    time.monotonic()
                    - self.pause_started
                )

            self.pause_started = None
            self.paused = False

        print("Recording resumed.")

        return "Recording resumed."

    # --------------------------------------------------
    # FINALIZE VIDEO AND AUDIO
    # --------------------------------------------------

    def stop(self):

        with self.lock:

            if not self.active:
                raise RuntimeError(
                    "There is no active recording."
                )

            # Account for a recording stopped while paused.
            if self.paused and self.pause_started is not None:

                self.total_paused_time += (
                    time.monotonic()
                    - self.pause_started
                )

                self.pause_started = None

            self.active = False
            self.paused = False

        # Finish audio first so its final duration is known.
        self.audio_queue.put(None)

        self.audio_thread.join()

        # Now finish video using the audio duration.
        self.video_queue.put(None)

        self.video_thread.join()

        if self.audio_error:
            raise RuntimeError(
                f"Audio recording failed: {self.audio_error}"
            )

        if self.video_error:
            raise RuntimeError(
                f"Video recording failed: {self.video_error}"
            )

        if (
            not self.temp_video.exists()
            or not self.temp_audio.exists()
        ):

            raise RuntimeError(
                "Temporary recording files are missing."
            )

        if self.temp_video.stat().st_size == 0:

            raise RuntimeError(
                "No video frames were recorded."
            )

        if self.temp_audio.stat().st_size <= 44:

            raise RuntimeError(
                "No audio samples were recorded."
            )

        # Combine temporary video and audio.
        self._combine_media()

        filepath = str(self.output_file)

        # Remove temporary files.
        if self.temp_directory is not None:

            self.temp_directory.cleanup()
            self.temp_directory = None

        print(
            f"Recording saved successfully: {filepath}"
        )

        return filepath

    # --------------------------------------------------
    # FFMPEG VIDEO / AUDIO COMBINATION
    # --------------------------------------------------

    def _combine_media(self):

        try:

            import imageio_ffmpeg

        except ImportError:

            raise RuntimeError(
                "imageio-ffmpeg is not installed."
            )

        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

        command = [

            ffmpeg,

            "-y",

            "-i",
            str(self.temp_video),

            "-i",
            str(self.temp_audio),

            "-map",
            "0:v:0",

            "-map",
            "1:a:0",

            "-c:v",
            "copy",

            "-c:a",
            "aac",

            "-b:a",
            "192k",

            "-movflags",
            "+faststart",

            str(self.output_file)

        ]

        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            creationflags=(
                subprocess.CREATE_NO_WINDOW
                if os.name == "nt"
                else 0
            )
        )

        if result.returncode != 0:

            error_message = (
                result.stderr[-3000:]
                if result.stderr
                else "Unknown FFmpeg error."
            )

            raise RuntimeError(
                f"MP4 conversion failed:\n{error_message}"
            )

        if (
            not self.output_file.exists()
            or self.output_file.stat().st_size == 0
        ):

            raise RuntimeError(
                "FFmpeg did not create the final MP4."
            )

    # --------------------------------------------------
    # CLEANUP
    # --------------------------------------------------

    def close(self):

        if self.active:

            try:

                self.stop()

            except Exception as error:

                print(
                    "Recorder shutdown error:",
                    error
                )