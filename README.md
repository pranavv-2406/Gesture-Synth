# 🎹 Gesture Synth

### GESTURE CONTROLLED MUSIC STUDIO

A webcam-based musical instrument that lets you create music using hand gestures. Gesture Synth combines real-time computer vision, musical synthesis, and an interactive desktop interface to turn your hands into a musical controller.

**Developed by Pranav S. Viswanadham**

[Email](mailto:Pranav.SViswanadham@gmail.com) · [Instagram](https://www.instagram.com/pranav.s.viswa/)

---

## ✨ Features

- **Real-Time Hand Tracking:** Uses your webcam and MediaPipe to detect and track hand movements.
- **Gesture-Controlled Music:** Play musical notes and chords through hand gestures.
- **Multiple Instruments:** Choose from a variety of orchestral, traditional, Indian, keyboard, electronic, and world instruments.
- **Musical Scales:** Switch between major and minor scales.
- **Wrist-Tilt Controls:** Change musical modes through wrist orientation.
- **Built-In Metronome:** Adjustable tempo from 40 to 240 BPM.
- **Lyrics Integration:** Search for songs and display synchronized lyrics through LRCLIB.
- **Video & Audio Recording:** Record webcam footage alongside generated music, with synchronized playback and MP4 export.
- **Recording Controls:** Pause, resume, and stop recordings directly within the application.
- **Interactive Interface:** A desktop interface with dedicated Instrument, Lyrics, and Recording sections.

---

## 💻 Download and Installation

### Windows Installer

The easiest way to use Gesture Synth is through the precompiled Windows installer.

**[Download Gesture Synth](https://github.com/pranavv-2406/Gesture-Synth/releases/latest)**

1. Download the latest Windows installer from the GitHub Releases page.
2. Run the installer.
3. Follow the installation instructions.
4. Launch Gesture Synth.

The packaged application includes its required runtime dependencies. You do not need to install Python separately.

### System Requirements

- Windows 10 or Windows 11
- Webcam
- Audio output device (speakers or headphones)
- Internet connection for lyrics functionality

---

## 🛠️ Running from Source

If you want to run the project directly from its source code:

### Requirements

- Python 3.12
- Windows 10 or Windows 11
- Webcam
- Required dependencies listed in `requirements.txt`

### Installation

Clone the repository:

```bash
git clone https://github.com/pranavv-2406/Gesture-Synth.git
```

Navigate to the project directory:

```bash
cd Gesture-Synth
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it in PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the application:

```bash
python main.py
```

---

## 🎼 Application Sections

### Instrument

Access the musical instrument interface, hand tracking, instrument selection, musical scales, and metronome.

### Lyrics

Search for songs and display available lyrics using the integrated LRCLIB service.

### Recording

Capture musical performances using synchronized webcam video and generated audio.

The recording system supports:

- Live webcam footage recording.
- Simultaneous recording of generated music.
- Synchronized video and audio playback.
- Pause and resume functionality.
- MP4 video export.

Recordings are automatically saved to:

```text
Videos\Gesture Synth\Recordings
```

---

## 📁 Project Structure

```text
Gesture-Synth/
│
├── main.py
├── audio.py
├── hands.py
├── music.py
├── recorder.py
│
├── index.html
├── style.css
├── main.js
│
├── hand_landmarker.task
│
├── soundfonts/
│
├── fluidsynth-v2.6.4-win10-x64-cpp11/
│
├── requirements.txt
├── GestureSynth.spec
├── GestureSynth-Installer.iss
├── THIRD-PARTY-LICENSES.md
└── README.md
```

---

## 🧰 Technologies Used

| Technology | Purpose |
|---|---|
| Python | Core application logic |
| PySide6 | Desktop application interface |
| Qt WebEngine | Embedded web interface |
| MediaPipe | Real-time hand tracking |
| OpenCV | Webcam and image processing |
| FluidSynth | Musical audio synthesis |
| SoundFont | Instrument sounds |
| JavaScript | Interactive interface functionality |
| HTML & CSS | User interface |
| LRCLIB API | Lyrics search and retrieval |
| imageio-ffmpeg | FFmpeg integration for video and audio processing |
| PyInstaller | Application packaging |
| Inno Setup | Windows installer creation |

---

## ⚖️ Copyright and Intellectual Property

**Copyright © 2026 Pranav S. Viswanadham. All rights reserved.**

Gesture Synth, including its original source code, application design, interface implementation, and original creative elements, is the intellectual property of its developer.

Unless expressly authorized in writing by the copyright holder, no permission is granted to:

- Copy or reproduce the original project code.
- Modify, adapt, or create derivative versions of the original project for distribution.
- Redistribute or republish the application or its original source code.
- Repackage the application under another name.
- Claim authorship or ownership of the original project or its components.

Viewing this public repository does not grant a general license to reuse, modify, or redistribute its original contents. Any permissions required by GitHub's platform terms or applicable law remain unaffected.

**Third-party components are not owned by the developer of Gesture Synth.** Their respective licenses and redistribution requirements continue to apply. Refer to [`THIRD-PARTY-LICENSES.md`](THIRD-PARTY-LICENSES.md) for the project's third-party component information.

For licensing inquiries or written permission to use Gesture Synth, contact:

**Pranav S. Viswanadham**  
Email: Pranav.SViswanadham@gmail.com

---

## 👨‍💻 Developer

**Pranav S. Viswanadham**

Created and developed independently.

[GitHub Repository](https://github.com/pranavv-2406/Gesture-Synth)  
[Instagram](https://www.instagram.com/pranav.s.viswa/)  
[Email](mailto:Pranav.SViswanadham@gmail.com)

---

*Gesture Synth — Turn your gestures into music.*
