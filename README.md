# Gesture Synth

**Play music using hand gestures.**

Gesture Synth is a gesture-controlled musical instrument built with Python, MediaPipe, and PySide6. It uses your webcam to track hand movements and translate gestures into musical chords and scales in real time.

## Features

- **Hand Tracking:** Uses your webcam to recognize hand gestures in real time.
- **Gesture-Based Music:** Play musical chords and scales using hand movements.
- **Instrument Selection:** Switch between different instruments.
- **Major and Minor Modes:** Change the musical mode using wrist orientation.
- **Metronome:** Keep time while playing.
- **Audio Recording:** Record your performances, including the metronome, and save them as WAV files.
- **Lyrics Search:** Search for song lyrics using the LRCLIB API.
- **English and Telugu Support:** Search for lyrics in both languages.

## Technologies Used

- Python
- MediaPipe
- OpenCV
- PySide6
- Qt WebEngine
- FluidSynth
- JavaScript, HTML, and CSS
- LRCLIB API

## Installation

### Windows Installer

Download the latest `GestureSynth-Setup.exe` from the [Releases](../../releases) section of this repository.

Run the installer and follow the installation instructions.

### Running from Source

1. Install Python and Git.
2. Clone this repository.
3. Create and activate a virtual environment.
4. Install the dependencies listed in `requirements.txt`.
5. Run `main.py`.

Some additional assets, including the MediaPipe hand-tracking model and SoundFont, are required.

## Requirements

- Windows 10 or later
- A working webcam
- Audio output device
- Internet connection for lyrics searching

## Developer

**Developed by Pranav S. Viswanadham**

- Email: [Pranav.SViswanadham@gmail.com]
- Instagram: [@pranav.s.viswa]

---

*Gesture Synth — Turning hand movements into music.*
