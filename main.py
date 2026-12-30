import sys
import json
import urllib.request
import urllib.parse
import urllib.error

from pathlib import Path

from PySide6.QtCore import (
    QObject,
    Signal,
    Slot,
    QUrl,
    QRunnable,
    QThreadPool
)

from PySide6.QtGui import QDesktopServices

from PySide6.QtWidgets import QApplication, QMainWindow
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebChannel import QWebChannel

from hands import HandTracker
from audio import AudioEngine
from recorder import AVRecorder


BASE_DIR = Path(__file__).resolve().parent


# --------------------------------------------------
# LYRICS SEARCH WORKER
# --------------------------------------------------

class LyricsWorkerSignals(QObject):

    results = Signal(str)
    error = Signal(str)
    finished = Signal()


class LyricsWorker(QRunnable):

    def __init__(self, query):

        super().__init__()

        self.query = query
        self.signals = LyricsWorkerSignals()

    def run(self):

        try:

            encoded_query = urllib.parse.urlencode({
                "q": self.query
            })

            url = (
                "https://lrclib.net/api/search?"
                + encoded_query
            )

            request = urllib.request.Request(
                url,
                headers={
                    "User-Agent": "Gesture Synth/1.0"
                }
            )

            with urllib.request.urlopen(
                request,
                timeout=15
            ) as response:

                data = response.read().decode("utf-8")

            json.loads(data)

            self.signals.results.emit(data)

        except urllib.error.HTTPError as error:

            self.signals.error.emit(
                f"LRCLIB returned an HTTP error: {error.code}"
            )

        except Exception as error:

            self.signals.error.emit(
                f"Lyrics search failed: {error}"
            )

        finally:

            self.signals.finished.emit()


# --------------------------------------------------
# PYTHON / JAVASCRIPT BRIDGE
# --------------------------------------------------

class Bridge(QObject):

    camera_frame = Signal(str)
    hand_data = Signal(str)
    status_changed = Signal(str)

    recording_status = Signal(str)
    recording_saved = Signal(str)

    lyrics_search_results = Signal(str)
    lyrics_search_error = Signal(str)

    def __init__(self):

        super().__init__()

        self.tracker = None

        # --------------------------------------------------
        # AUDIO ENGINE
        # --------------------------------------------------

        self.audio = AudioEngine()

        # --------------------------------------------------
        # SHARED VIDEO + AUDIO RECORDER
        # --------------------------------------------------

        self.recorder = AVRecorder()

        # Connect the shared recorder to the audio engine.
        self.audio.set_recorder(self.recorder)

        print("AVRecorder initialized.")

        # --------------------------------------------------
        # LYRICS WORKERS
        # --------------------------------------------------

        self.lyrics_pool = QThreadPool(self)
        self.lyrics_pool.setMaxThreadCount(2)

        self.lyrics_workers = set()

    # --------------------------------------------------
    # EXTERNAL LINKS
    # --------------------------------------------------

    @Slot(str)
    def open_external_url(self, url):

        try:

            parsed_url = QUrl(url)

            if not parsed_url.isValid():
                return

            if parsed_url.scheme().lower() not in (
                "https",
                "http",
                "mailto"
            ):

                print("Blocked unsupported URL:", url)
                return

            opened = QDesktopServices.openUrl(parsed_url)

            if opened:
                print("Opened external link:", url)

            else:
                print("Could not open external link:", url)

        except Exception as error:

            print("External link error:", error)

    # --------------------------------------------------
    # CAMERA
    # --------------------------------------------------

    @Slot()
    def start_camera(self):

        if self.tracker and self.tracker.isRunning():
            return

        self.tracker = HandTracker()

        # Connect the shared recorder to the webcam tracker.
        self.tracker.set_recorder(self.recorder)

        self.tracker.frame_ready.connect(
            self.camera_frame.emit
        )

        self.tracker.hand_data.connect(
            self.hand_data.emit
        )

        self.tracker.status_changed.connect(
            self.status_changed.emit
        )

        self.tracker.start()

        print("Camera tracker started.")

    @Slot()
    def stop_camera(self):

        if self.tracker and self.tracker.isRunning():

            self.tracker.stop()

        self.tracker = None

        self.stop_chord()

        print("Camera tracker stopped.")

    # --------------------------------------------------
    # CHORD PLAYBACK
    # --------------------------------------------------

    @Slot(int, str, int, int)
    def play_chord(
        self,
        degree,
        chord_type,
        inversion,
        octave_shift
    ):

        try:

            notes = self.audio.play_chord(
                degree=degree,
                chord_type=chord_type or None,
                inversion=inversion,
                octave_shift=octave_shift
            )

            print("Playing chord:", notes)

        except Exception as error:

            print("Audio error:", error)

            self.status_changed.emit(
                f"Audio error: {error}"
            )

    @Slot()
    def stop_chord(self):

        self.audio.stop()

    # --------------------------------------------------
    # AUDIO SETTINGS
    # --------------------------------------------------

    @Slot(float)
    def set_volume(self, volume):

        self.audio.set_volume(volume)

    @Slot(str)
    def set_instrument(self, instrument):

        self.audio.set_instrument(instrument)

    @Slot(str)
    def set_scale(self, scale):

        try:

            self.audio.set_scale(scale)

            print("Scale changed to:", scale)

        except Exception as error:

            print("Scale error:", error)

    # --------------------------------------------------
    # METRONOME CONTROLS
    # --------------------------------------------------

    @Slot(int)
    def set_metronome_bpm(self, bpm):

        self.audio.set_metronome_bpm(bpm)

        print("Metronome BPM:", bpm)

    @Slot()
    def start_metronome(self):

        self.audio.start_metronome()

        print("Metronome started")

    @Slot()
    def stop_metronome(self):

        self.audio.stop_metronome()

        print("Metronome paused")

    # --------------------------------------------------
    # RECORDING CONTROLS
    # --------------------------------------------------

    @Slot()
    def start_recording(self):

        try:

            # A webcam session must be running so the
            # recorder can receive video frames.
            if (
                self.tracker is None
                or not self.tracker.isRunning()
            ):

                raise RuntimeError(
                    "Please start the camera before recording."
                )

            message = self.audio.start_recording()

            self.recording_status.emit(message)

            print(message)

        except Exception as error:

            message = f"Recording error: {error}"

            self.recording_status.emit(message)

            print(message)

    @Slot()
    def pause_recording(self):

        try:

            message = self.audio.pause_recording()

            self.recording_status.emit(message)

            print(message)

        except Exception as error:

            message = f"Recording error: {error}"

            self.recording_status.emit(message)

            print(message)

    @Slot()
    def resume_recording(self):

        try:

            message = self.audio.resume_recording()

            self.recording_status.emit(message)

            print(message)

        except Exception as error:

            message = f"Recording error: {error}"

            self.recording_status.emit(message)

            print(message)

    @Slot()
    def stop_recording(self):

        try:

            filepath = self.audio.stop_recording()

            message = f"Recording saved: {filepath}"

            self.recording_saved.emit(filepath)
            self.recording_status.emit(message)

            print(message)

        except Exception as error:

            message = f"Recording error: {error}"

            self.recording_status.emit(message)

            print(message)

    # --------------------------------------------------
    # LYRICS SEARCH
    # --------------------------------------------------

    @Slot(str)
    def search_lyrics(self, query):

        query = query.strip()

        if not query:

            self.lyrics_search_error.emit(
                "Please enter a song or artist name."
            )

            return

        print("Searching LRCLIB:", query)

        worker = LyricsWorker(query)

        self.lyrics_workers.add(worker)

        worker.signals.results.connect(
            self.lyrics_search_results.emit
        )

        worker.signals.error.connect(
            self.lyrics_search_error.emit
        )

        worker.signals.finished.connect(
            lambda worker=worker:
            self.lyrics_workers.discard(worker)
        )

        self.lyrics_pool.start(worker)


# --------------------------------------------------
# MAIN WINDOW
# --------------------------------------------------

class GestureSynth(QMainWindow):

    def __init__(self):

        super().__init__()

        self.setWindowTitle("Gesture Synth")
        self.resize(1400, 850)
        self.setMinimumSize(1000, 650)

        self.browser = QWebEngineView()

        self.bridge = Bridge()

        self.channel = QWebChannel()

        self.channel.registerObject(
            "bridge",
            self.bridge
        )

        self.browser.page().setWebChannel(
            self.channel
        )

        self.setCentralWidget(self.browser)

        self.browser.load(
            QUrl.fromLocalFile(
                str(BASE_DIR / "index.html")
            )
        )

    # --------------------------------------------------
    # APPLICATION SHUTDOWN
    # --------------------------------------------------

    def closeEvent(self, event):

        print("Shutting down Gesture Synth...")

        # Stop webcam first so no more frames are queued.
        self.bridge.stop_camera()

        # Close audio engine.
        # If a recording is active, AudioEngine.close()
        # attempts to finalize it.
        self.bridge.audio.close()

        print("Gesture Synth shutdown complete.")

        event.accept()


# --------------------------------------------------
# APPLICATION ENTRY POINT
# --------------------------------------------------

def main():

    app = QApplication(sys.argv)

    app.setApplicationName("Gesture Synth")

    window = GestureSynth()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()