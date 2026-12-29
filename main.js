let bridge = null;

// ==============================
// EXTERNAL DEVELOPER LINKS
// ==============================

document.addEventListener("click", function(event) {

    const instagramLink = event.target.closest(
        '.developer-links a[href*="instagram.com"]'
    );

    if (!instagramLink) return;

    event.preventDefault();

    if (bridge) {

        bridge.open_external_url(instagramLink.href);

    } else {

        console.error("Python bridge is not connected.");

    }

});

const canvas = document.getElementById("view");
const ctx = canvas.getContext("2d");

const status = document.getElementById("status");
const tracking = document.getElementById("tracking");

const instrumentSelector = document.getElementById("instrument");
const bpmSlider = document.getElementById("bpmSlider");
const bpmDisplay = document.getElementById("bpmDisplay");
const metronomeToggle = document.getElementById("metronomeToggle");
const metronomeStatus = document.getElementById("metronomeStatus");
const beatIndicator = document.getElementById("beatIndicator");
const systemStatus = document.getElementById("systemStatus");

// Navigation
const instrumentTab = document.getElementById("instrumentTab");
const lyricsTab = document.getElementById("lyricsTab");
const recordingTab = document.getElementById("recordingTab");

// Panels
const instrumentPanel = document.getElementById("instrumentPanel");
const lyricsPanel = document.getElementById("lyricsPanel");
const recordingPanel = document.getElementById("recordingPanel");

// Recording elements
const recordStart = document.getElementById("recordStart");
const recordPause = document.getElementById("recordPause");
const recordResume = document.getElementById("recordResume");
const recordStop = document.getElementById("recordStop");

const recordingStatus = document.getElementById("recordingStatus");
const recordingFile = document.getElementById("recordingFile");
const recordingStatusBox = document.getElementById("recordingStatusBox");

// Lyrics elements
const lyricsSearchInput = document.getElementById("lyricsSearchInput");
const lyricsSearchButton = document.getElementById("lyricsSearchButton");
const lyricsMessage = document.getElementById("lyricsMessage");
const lyricsResults = document.getElementById("lyricsResults");

const lyricsSearchView = document.getElementById("lyricsSearchView");
const lyricsDisplayView = document.getElementById("lyricsDisplayView");
const lyricsBackButton = document.getElementById("lyricsBackButton");

const lyricsSongTitle = document.getElementById("lyricsSongTitle");
const lyricsSongArtist = document.getElementById("lyricsSongArtist");
const lyricsText = document.getElementById("lyricsText");

let lyricsSearchInProgress = false;

let cameraActive = false;
let detectedHands = [];

let lastPlayedGesture = null;

let metronomeActive = false;
let beatTimer = null;

let recordingState = "stopped";


// ==============================
// RIGHT PANEL NAVIGATION
// ==============================

function showPanel(panel) {

    instrumentPanel.hidden = panel !== "instrument";
    lyricsPanel.hidden = panel !== "lyrics";
    recordingPanel.hidden = panel !== "recording";

    instrumentTab.classList.toggle("active", panel === "instrument");
    lyricsTab.classList.toggle("active", panel === "lyrics");
    recordingTab.classList.toggle("active", panel === "recording");

}

instrumentTab.addEventListener("click", function() {
    showPanel("instrument");
});

lyricsTab.addEventListener("click", function() {
    showPanel("lyrics");
});

recordingTab.addEventListener("click", function() {
    showPanel("recording");
});


// ==============================
// LYRICS LIBRARY - PYTHON / LRCLIB
// ==============================

function searchLyrics() {

    const query = lyricsSearchInput.value.trim();

    if (!query || lyricsSearchInProgress) return;

    if (!bridge) {

        lyricsMessage.textContent =
            "Lyrics service is not connected yet.";

        return;
    }

    lyricsSearchInProgress = true;
    lyricsSearchButton.disabled = true;

    lyricsMessage.textContent = "Searching for songs...";
    lyricsResults.replaceChildren();

    bridge.search_lyrics(query);

}


// Handle successful search results from Python
function handleLyricsResults(data) {

    lyricsSearchInProgress = false;
    lyricsSearchButton.disabled = false;

    try {

        const songs = JSON.parse(data);

        if (!Array.isArray(songs)) {

            throw new Error("Invalid search results.");

        }

        if (!songs.length) {

            lyricsMessage.textContent =
                "No songs found. Try another search.";

            return;
        }

        lyricsMessage.textContent =
            `Found ${songs.length} results. Select a song:`;

        lyricsResults.replaceChildren();

        songs.forEach(song => {

            const result = document.createElement("button");

            result.className = "lyrics-result";

            const title = document.createElement("strong");

            title.textContent =
                song.trackName || "Unknown Song";

            const artist = document.createElement("span");

            artist.textContent =
                song.artistName || "Unknown Artist";

            result.appendChild(title);
            result.appendChild(artist);

            result.addEventListener("click", function() {

                displayLyrics(song);

            });

            lyricsResults.appendChild(result);

        });

    }

    catch (error) {

        console.error("Lyrics results error:", error);

        lyricsMessage.textContent =
            "Could not process the search results.";

    }

}


// Handle search errors from Python
function handleLyricsError(message) {

    lyricsSearchInProgress = false;
    lyricsSearchButton.disabled = false;

    console.error("Lyrics search error:", message);

    lyricsMessage.textContent = message;

}


// Display selected song
function displayLyrics(song) {

    lyricsSearchView.hidden = true;
    lyricsDisplayView.hidden = false;

    lyricsSongTitle.textContent =
        song.trackName || "Unknown Song";

    lyricsSongArtist.textContent =
        song.artistName || "Unknown Artist";

    lyricsText.textContent = "";

    let lyrics = song.plainLyrics;

    // Fall back to synced lyrics if plain lyrics are unavailable.
    if (!lyrics && song.syncedLyrics) {

        lyrics = song.syncedLyrics.replace(
            /\[\d{2}:\d{2}(?:\.\d{2,3})?\]/g,
            ""
        );

    }

    if (song.instrumental) {

        lyricsText.textContent =
            "This is an instrumental track.";

    }

    else if (lyrics) {

        lyricsText.textContent = lyrics.trim();

    }

    else {

        lyricsText.textContent =
            "Lyrics are not available for this song.";

    }

}


// Back to search
lyricsBackButton.addEventListener("click", function() {

    lyricsDisplayView.hidden = true;
    lyricsSearchView.hidden = false;

});


// Search button
lyricsSearchButton.addEventListener("click", searchLyrics);


// Enter key
lyricsSearchInput.addEventListener("keydown", function(event) {

    if (event.key === "Enter") {
        searchLyrics();
    }

});


// ==============================
// CHORD CONTROLS
// ==============================

function stopChord() {

    if (bridge) {
        bridge.stop_chord();
    }

    lastPlayedGesture = null;
}


function playGestureChord(leftHand, rightHand) {

    if (!bridge || !cameraActive) return;

    const degreeMap = {
        "1": 1,
        "2": 2,
        "3": 3,
        "4": 4,
        "5": 5,
        "VI": 6,
        "VII": 7
    };

    const degree = degreeMap[leftHand.scale_degree];

    const mode = leftHand.mode || "major";

    if (mode !== window.currentMode) {

        window.currentMode = mode;

        bridge.set_scale(mode);

        lastPlayedGesture = null;
    }

    if (!degree) {

        stopChord();

        return;
    }

    const rightFingers = rightHand.fingers;

    const fingerCount = [
        rightFingers.index,
        rightFingers.middle,
        rightFingers.ring,
        rightFingers.pinky
    ].filter(Boolean).length;

    if (fingerCount === 0) {

        stopChord();

        return;
    }

    let chordType = "";
    let inversion = 0;

    if (fingerCount === 1) {

        chordType = "";
        inversion = 0;

    } else if (fingerCount === 2) {

        chordType = "";
        inversion = 1;

    } else if (fingerCount === 3) {

        chordType = "major7";
        inversion = 0;

    } else {

        chordType = "dominant7";
        inversion = 0;

    }

    const octaveShift = rightFingers.thumb ? -1 : 1;

    const wristY = rightHand.landmarks[0].y;

    const volume = Math.max(
        0,
        Math.min(
            1,
            (0.85 - wristY) / 0.65
        )
    );

    bridge.set_volume(volume);

    const gestureKey = [
        degree,
        chordType,
        inversion,
        octaveShift
    ].join("-");

    if (gestureKey !== lastPlayedGesture) {

        lastPlayedGesture = gestureKey;

        bridge.play_chord(
            degree,
            chordType,
            inversion,
            octaveShift
        );

    }

    tracking.textContent =
        `Degree ${degree} | ${fingerCount} right fingers | Volume ${Math.round(volume * 100)}%`;
}


// ==============================
// INSTRUMENT SELECTOR
// ==============================

function changeInstrument() {

    if (!bridge) return;

    const instrument = instrumentSelector.value;

    try {

        bridge.set_instrument(instrument);

        lastPlayedGesture = null;

        systemStatus.textContent =
            `Instrument: ${instrumentSelector.options[instrumentSelector.selectedIndex].text}`;

    }

    catch (error) {

        console.error("Instrument selection error:", error);

        systemStatus.textContent =
            "Could not change instrument.";

    }

}


instrumentSelector.addEventListener(
    "change",
    changeInstrument
);


// ==============================
// METRONOME
// ==============================

function flashBeat() {

    beatIndicator.classList.add("active");

    setTimeout(function() {

        beatIndicator.classList.remove("active");

    }, 120);

}


function startBeatAnimation() {

    stopBeatAnimation();

    const bpm = Number(bpmSlider.value);

    const interval = 60000 / bpm;

    flashBeat();

    beatTimer = setInterval(function() {

        flashBeat();

    }, interval);

}


function stopBeatAnimation() {

    if (beatTimer !== null) {

        clearInterval(beatTimer);

        beatTimer = null;
    }

    beatIndicator.classList.remove("active");

}


function updateBPM() {

    const bpm = Number(bpmSlider.value);

    bpmDisplay.textContent = `${bpm} BPM`;

    if (bridge) {

        bridge.set_metronome_bpm(bpm);

    }

    if (metronomeActive) {

        startBeatAnimation();

    }

}


function startMetronome() {

    if (!bridge || metronomeActive) return;

    bridge.start_metronome();

    metronomeActive = true;

    metronomeToggle.textContent = "Pause Metronome";

    metronomeStatus.textContent = "Metronome running";

    systemStatus.textContent = "Metronome active";

    startBeatAnimation();

}


function stopMetronome() {

    if (!bridge || !metronomeActive) return;

    bridge.stop_metronome();

    metronomeActive = false;

    stopBeatAnimation();

    metronomeToggle.textContent = "Start Metronome";

    metronomeStatus.textContent = "Metronome paused";

    systemStatus.textContent = "System ready";

}


bpmSlider.addEventListener("input", updateBPM);


metronomeToggle.addEventListener("click", function() {

    if (metronomeActive) {

        stopMetronome();

    } else {

        startMetronome();

    }

});


// ==============================
// RECORDING CONTROLS
// ==============================

function updateRecordingButtons() {

    recordStart.disabled = recordingState !== "stopped";

    recordPause.disabled = recordingState !== "recording";

    recordResume.disabled = recordingState !== "paused";

    recordStop.disabled = recordingState === "stopped";

}


function startRecording() {

    if (!bridge || recordingState !== "stopped") return;

    recordingFile.textContent = "Recording in progress...";

    bridge.start_recording();

}


function pauseRecording() {

    if (!bridge || recordingState !== "recording") return;

    bridge.pause_recording();

}


function resumeRecording() {

    if (!bridge || recordingState !== "paused") return;

    bridge.resume_recording();

}


function stopRecording() {

    if (!bridge || recordingState === "stopped") return;

    bridge.stop_recording();

}


recordStart.addEventListener("click", startRecording);

recordPause.addEventListener("click", pauseRecording);

recordResume.addEventListener("click", resumeRecording);

recordStop.addEventListener("click", stopRecording);


function handleRecordingStatus(message) {

    recordingStatus.textContent = message;

    recordingStatusBox.classList.remove("recording", "paused");

    if (message === "Recording started.") {

        recordingState = "recording";

        recordingStatusBox.classList.add("recording");

        systemStatus.textContent = "Recording audio";

    }

    else if (message === "Recording paused.") {

        recordingState = "paused";

        recordingStatusBox.classList.add("paused");

        systemStatus.textContent = "Recording paused";

    }

    else if (message === "Recording resumed.") {

        recordingState = "recording";

        recordingStatusBox.classList.add("recording");

        systemStatus.textContent = "Recording audio";

    }

    else if (message.startsWith("Recording saved:")) {

        recordingState = "stopped";

        systemStatus.textContent = "Recording saved";

    }

    else if (message.startsWith("Recording error:")) {

        if (message.toLowerCase().includes("not recording")) {

            recordingState = "stopped";

        }

        systemStatus.textContent = message;

    }

    updateRecordingButtons();

}


// ==============================
// PYTHON CONNECTION
// ==============================

new QWebChannel(
    qt.webChannelTransport,
    function(channel) {

        bridge = channel.objects.bridge;

        // Initialize instrument.
        changeInstrument();

        // Initialize BPM.
        updateBPM();

        // Initialize recording buttons.
        updateRecordingButtons();


        // Recording status
        bridge.recording_status.connect(function(message) {

            handleRecordingStatus(message);

        });


        // Recording saved
        bridge.recording_saved.connect(function(filepath) {

            recordingFile.textContent = filepath;

        });


        // Lyrics search results
        bridge.lyrics_search_results.connect(function(data) {

            handleLyricsResults(data);

        });


        // Lyrics search errors
        bridge.lyrics_search_error.connect(function(message) {

            handleLyricsError(message);

        });


        // Camera frames
        bridge.camera_frame.connect(function(data) {

            const img = new Image();

            img.onload = function() {

                ctx.clearRect(
                    0,
                    0,
                    canvas.width,
                    canvas.height
                );

                ctx.drawImage(
                    img,
                    0,
                    0,
                    canvas.width,
                    canvas.height
                );

            };

            img.src = "data:image/jpeg;base64," + data;

        });


        // Hand tracking
        bridge.hand_data.connect(function(data) {

            try {

                detectedHands = JSON.parse(data);

                if (detectedHands.length === 0) {

                    tracking.textContent = "No hands detected";

                    stopChord();

                    return;
                }

                const leftHand = detectedHands.find(
                    hand => hand.handedness === "Left"
                );

                const rightHand = detectedHands.find(
                    hand => hand.handedness === "Right"
                );

                if (!leftHand || !rightHand) {

                    tracking.textContent =
                        "Show both hands to play";

                    stopChord();

                    return;
                }

                playGestureChord(
                    leftHand,
                    rightHand
                );

            }

            catch (error) {

                console.error(
                    "Hand data error:",
                    error
                );

                stopChord();

            }

        });


        // Camera status
        bridge.status_changed.connect(function(message) {

            status.textContent = message;

            if (message === "Camera active") {

                cameraActive = true;

                tracking.textContent =
                    "Show both hands to play";

            }

            else if (message === "Camera off") {

                cameraActive = false;

                detectedHands = [];

                stopChord();

                tracking.textContent =
                    "Waiting for camera";

            }

        });

    }
);


// ==============================
// CAMERA BUTTONS
// ==============================

document.getElementById("start").onclick = function() {

    if (bridge) {

        bridge.start_camera();

        status.textContent = "Starting camera...";

    }

};


document.getElementById("stop").onclick = function() {

    if (bridge) {

        bridge.stop_camera();

        ctx.clearRect(
            0,
            0,
            canvas.width,
            canvas.height
        );

        cameraActive = false;

        stopChord();

        status.textContent = "Camera off";

        tracking.textContent = "Waiting for camera";

    }

};


// Initial panel
showPanel("instrument");