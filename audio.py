import os
import sys
import threading
import wave
from pathlib import Path

import numpy as np
import sounddevice as sd

from music import MusicEngine


# --------------------------------------------------
# FLUIDSYNTH WINDOWS DLL SETUP
# --------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parent

if getattr(sys, "frozen", False):
    # Packaged PyInstaller application
    RESOURCE_DIR = Path(sys._MEIPASS)
    DLL_DIR = RESOURCE_DIR
else:
    # Normal Python development environment
    RESOURCE_DIR = PROJECT_DIR
    DLL_DIR = (
        PROJECT_DIR
        / "fluidsynth-v2.6.4-win10-x64-cpp11"
        / "bin"
    )

SOUNDFONT = (
    RESOURCE_DIR
    / "soundfonts"
    / "GeneralUser-GS.sf2"
)

_dll_handle = os.add_dll_directory(str(DLL_DIR))

os.environ["PATH"] = (
    str(DLL_DIR)
    + os.pathsep
    + os.environ["PATH"]
)

import fluidsynth


# --------------------------------------------------
# AUDIO ENGINE
# --------------------------------------------------

class AudioEngine:

    # General MIDI program numbers (zero-based).
    INSTRUMENTS = {
        "piano": 0,
        "grand piano": 0,
        "bright piano": 1,
        "electric piano": 4,
        "harpsichord": 6,
        "clavinet": 7,

        "organ": 16,
        "church organ": 19,
        "reed organ": 20,

        "guitar": 24,
        "acoustic guitar": 25,
        "electric guitar": 27,
        "clean guitar": 27,
        "muted guitar": 28,
        "overdriven guitar": 29,
        "distortion guitar": 30,

        "bass": 32,
        "electric bass": 33,
        "finger bass": 33,
        "slap bass": 36,
        "synth bass": 38,

        "violin": 40,
        "viola": 41,
        "cello": 42,
        "contrabass": 43,
        "double bass": 43,
        "tremolo strings": 44,
        "pizzicato strings": 45,
        "harp": 46,
        "timpani": 47,

        "trumpet": 56,
        "trombone": 57,
        "tuba": 58,
        "muted trumpet": 59,
        "french horn": 60,
        "horn": 60,

        "soprano saxophone": 64,
        "alto saxophone": 65,
        "tenor saxophone": 66,
        "baritone saxophone": 67,
        "oboe": 68,
        "english horn": 69,
        "bassoon": 70,
        "clarinet": 71,

        "piccolo": 72,
        "flute": 73,
        "recorder": 74,
        "pan flute": 75,
        "bottle": 76,
        "shakuhachi": 77,
        "whistle": 78,
        "ocarina": 79,

        "synth": 80,
        "synth lead": 80,
        "square lead": 80,
        "saw lead": 81,
        "synth pad": 88,
        "warm pad": 89,

        "sitar": 104,
        "banjo": 105,
        "shamisen": 106,
        "koto": 107,
        "kalimba": 108,
        "bagpipe": 109,
        "steel drums": 114,
        "woodblock": 115,
        "taiko drum": 116,
        "melodic tom": 117,
    }

    def __init__(self):

        self.music = MusicEngine()

        self.sample_rate = 44100
        self.output_device = 3

        self.volume = 0.35
        self.instrument = "piano"

        self.channel = 0
        self.active_notes = ()

        self.stream = None

        # Thread safety between audio callback
        # and gesture/UI controls.
        self.lock = threading.RLock()

        # Metronome
        self.metronome_active = False
        self.metronome_bpm = 120

        self.metronome_position = 0
        self.click_duration = 0.08

        # Recording
        self.recordings_dir = PROJECT_DIR / "recordings"
        self.recording_active = False
        self.recording_paused = False
        self.recording_chunks = []

        # Load SoundFont.
        if not DLL_DIR.exists():
            raise FileNotFoundError(
                f"FluidSynth DLL folder not found: {DLL_DIR}"
            )

        if not SOUNDFONT.exists():
            raise FileNotFoundError(
                f"SoundFont not found: {SOUNDFONT}"
            )

        print("Initializing FluidSynth...")

        self.synth = fluidsynth.Synth(
            samplerate=self.sample_rate
        )

        self.soundfont_id = self.synth.sfload(
            str(SOUNDFONT)
        )

        if self.soundfont_id == -1:
            raise RuntimeError(
                "Could not load GeneralUser GS SoundFont."
            )

        self.synth.program_select(
            self.channel,
            self.soundfont_id,
            0,
            0
        )

        print("FluidSynth initialized successfully.")
        print("GeneralUser GS SoundFont loaded.")

    # --------------------------------------------------
    # VOLUME
    # --------------------------------------------------

    def set_volume(self, volume):

        with self.lock:

            self.volume = max(
                0.0,
                min(1.0, float(volume))
            )

    # --------------------------------------------------
    # INSTRUMENT SELECTION
    # --------------------------------------------------

    def set_instrument(self, instrument):

        name = str(instrument).strip().lower()

        if name.isdigit():

            program = int(name)

        else:

            if name not in self.INSTRUMENTS:
                raise ValueError(
                    f"Unknown instrument: {instrument}"
                )

            program = self.INSTRUMENTS[name]

        if not 0 <= program <= 127:
            raise ValueError(
                "General MIDI programs must be 0-127."
            )

        with self.lock:

            # Release currently playing notes.
            for note in self.active_notes:

                self.synth.noteoff(
                    self.channel,
                    note
                )

            self.active_notes = ()

            self.synth.program_select(
                self.channel,
                self.soundfont_id,
                0,
                program
            )

            self.instrument = name

        print(
            f"Instrument changed: {name} "
            f"(program {program})"
        )

    # --------------------------------------------------
    # SCALE
    # --------------------------------------------------

    def set_scale(self, scale):

        self.music.set_scale(scale)

    # --------------------------------------------------
    # METRONOME
    # --------------------------------------------------

    def set_metronome_bpm(self, bpm):

        with self.lock:

            self.metronome_bpm = max(
                40,
                min(240, int(bpm))
            )

    def start_metronome(self):

        with self.lock:

            self.metronome_active = True
            self.metronome_position = 0

        self.start_stream()

    def stop_metronome(self):

        with self.lock:

            self.metronome_active = False

    def toggle_metronome(self):

        if self.metronome_active:

            self.stop_metronome()

        else:

            self.start_metronome()

    def generate_metronome_click(self, frames):

        click = np.zeros(frames, dtype=np.float32)

        if not self.metronome_active:
            return click

        beat_length = int(
            self.sample_rate * 60 / self.metronome_bpm
        )

        click_length = int(
            self.sample_rate * self.click_duration
        )

        positions = (
            self.metronome_position
            + np.arange(frames)
        )

        beat_positions = positions % beat_length

        active = beat_positions < click_length

        click[active] = (
            np.sin(
                2 * np.pi * 1400
                * beat_positions[active]
                / self.sample_rate
            )
            *
            np.exp(
                -beat_positions[active]
                / (self.sample_rate * 0.018)
            )
        )

        self.metronome_position += frames

        return click

    # --------------------------------------------------
    # AUDIO CALLBACK
    # --------------------------------------------------

    def audio_callback(
        self,
        outdata,
        frames,
        time_info,
        status
    ):

        with self.lock:

            # Get stereo audio from FluidSynth.
            samples = self.synth.get_samples(frames)

            audio = np.asarray(
                samples,
                dtype=np.float32
            ).reshape(-1, 2)

            # Convert stereo to mono because the
            # existing output stream uses one channel.
            audio_wave = audio.mean(axis=1) / 32768.0

            # Apply application volume.
            audio_wave *= self.volume

            # Generate metronome exactly once.
            click = self.generate_metronome_click(
                frames
            )

            audio_wave += click * 0.35

            audio_wave = np.clip(
                audio_wave,
                -1.0,
                1.0
            )

            # Record the exact audio sent to the speakers.
            # Only copy buffers while actively recording.
            if (
                self.recording_active
                and not self.recording_paused
            ):
                self.recording_chunks.append(
                    audio_wave.copy()
                )

            outdata[:, 0] = audio_wave.astype(
                np.float32
            )

    # --------------------------------------------------
    # STREAM MANAGEMENT
    # --------------------------------------------------

    def start_stream(self):

        if self.stream is not None:
            return

        self.stream = sd.OutputStream(
            samplerate=self.sample_rate,
            channels=1,
            dtype="float32",
            device=self.output_device,
            callback=self.audio_callback
        )

        self.stream.start()

    # --------------------------------------------------
    # AUDIO RECORDING
    # --------------------------------------------------

    def start_recording(self):

        with self.lock:

            if self.recording_active:
                raise RuntimeError(
                    "A recording is already in progress."
                )

        # Start audio output so recording captures
        # timing even before the first chord is played.
        self.start_stream()

        with self.lock:

            self.recording_chunks = []
            self.recording_active = True
            self.recording_paused = False

        print("Recording started.")

        return "Recording started."

    def pause_recording(self):

        with self.lock:

            if not self.recording_active:
                raise RuntimeError(
                    "There is no active recording."
                )

            if self.recording_paused:
                return "Recording is already paused."

            self.recording_paused = True

        print("Recording paused.")

        return "Recording paused."

    def resume_recording(self):

        with self.lock:

            if not self.recording_active:
                raise RuntimeError(
                    "There is no active recording."
                )

            if not self.recording_paused:
                return "Recording is already running."

            self.recording_paused = False

        print("Recording resumed.")

        return "Recording resumed."

    def stop_recording(self):

        # Stop collecting buffers and safely copy
        # the recorded audio out of the callback thread.
        with self.lock:

            if not self.recording_active:
                raise RuntimeError(
                    "There is no active recording."
                )

            self.recording_active = False
            self.recording_paused = False

            chunks = self.recording_chunks
            self.recording_chunks = []

        if not chunks:
            raise RuntimeError(
                "The recording contains no audio."
            )

        # Combine recorded audio.
        recorded_audio = np.concatenate(chunks)

        # Convert float audio into 16-bit PCM.
        pcm_audio = (
            np.clip(recorded_audio, -1.0, 1.0)
            * 32767
        ).astype(np.int16)

        # Create recordings folder if needed.
        self.recordings_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        # Find the next available recording number.
        recording_number = 1

        while True:

            filename = (
                f"Recording_{recording_number:03d}.wav"
            )

            filepath = self.recordings_dir / filename

            if not filepath.exists():
                break

            recording_number += 1

        # Save WAV file.
        with wave.open(str(filepath), "wb") as wav_file:

            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(self.sample_rate)

            wav_file.writeframes(
                pcm_audio.tobytes()
            )

        print(f"Recording saved: {filepath}")

        return str(filepath)

    # --------------------------------------------------
    # CHORD PLAYBACK
    # --------------------------------------------------

    def play_chord(
        self,
        degree,
        chord_type=None,
        inversion=0,
        octave_shift=0
    ):

        midi_notes = self.music.get_chord(
            degree=degree,
            chord_type=chord_type,
            inversion=inversion,
            octave_shift=octave_shift
        )

        with self.lock:

            # Release previous chord.
            for note in self.active_notes:

                self.synth.noteoff(
                    self.channel,
                    note
                )

            self.active_notes = tuple(midi_notes)

            # Play new chord.
            for note in self.active_notes:

                self.synth.noteon(
                    self.channel,
                    note,
                    100
                )

        self.start_stream()

        return midi_notes

    def stop(self):

        with self.lock:

            for note in self.active_notes:

                self.synth.noteoff(
                    self.channel,
                    note
                )

            self.active_notes = ()

    # --------------------------------------------------
    # SHUTDOWN
    # --------------------------------------------------

    def close(self):

        # Finish an active recording before shutdown.
        if self.recording_active:

            try:
                self.stop_recording()

            except Exception as error:
                print("Recording save error:", error)

        self.stop()

        self.stop_metronome()

        if self.stream is not None:

            self.stream.stop()
            self.stream.close()

            self.stream = None

        with self.lock:

            self.synth.delete()

        print("FluidSynth shut down.")