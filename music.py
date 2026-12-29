class MusicEngine:

    NOTES = [
        "C", "C#", "D", "D#", "E", "F",
        "F#", "G", "G#", "A", "A#", "B"
    ]

    SCALES = {
        "major": [0, 2, 4, 5, 7, 9, 11],
        "minor": [0, 2, 3, 5, 7, 8, 10]
    }

    CHORD_TYPES = {
        "major": [0, 4, 7],
        "minor": [0, 3, 7],
        "diminished": [0, 3, 6],
        "major7": [0, 4, 7, 11],
        "minor7": [0, 3, 7, 10],
        "dominant7": [0, 4, 7, 10],
        "diminished7": [0, 3, 6, 9]
    }

    def __init__(self, key="C", scale="major", octave=4):

        self.key = key
        self.scale = scale
        self.octave = octave

    def set_key(self, key):

        if key not in self.NOTES:
            raise ValueError("Invalid musical key")

        self.key = key

    def set_scale(self, scale):

        if scale not in self.SCALES:
            raise ValueError("Invalid scale")

        self.scale = scale

    def set_octave(self, octave):

        self.octave = max(0, min(8, octave))

    def note_to_midi(self, note, octave):

        note_index = self.NOTES.index(note)

        return (octave + 1) * 12 + note_index

    def midi_to_frequency(self, midi):

        return 440 * (2 ** ((midi - 69) / 12))

    def get_scale_notes(self):

        root = self.NOTES.index(self.key)

        intervals = self.SCALES[self.scale]

        return [
            self.NOTES[(root + interval) % 12]
            for interval in intervals
        ]

    def get_degree(self, degree):

        if degree < 1 or degree > 7:
            raise ValueError("Degree must be between 1 and 7")

        return self.get_scale_notes()[degree - 1]

    def get_chord(self, degree, chord_type=None,
                  inversion=0, octave_shift=0):

        scale_intervals = self.SCALES[self.scale]

        root_index = self.NOTES.index(self.key)

        degree_index = degree - 1

        if degree_index < 0 or degree_index > 6:
            raise ValueError("Degree must be between 1 and 7")

        # Build the diatonic triad from the selected scale.

        root_interval = scale_intervals[degree_index]

        intervals = [
            scale_intervals[(degree_index + i) % 7]
            - root_interval
            + (12 if degree_index + i >= 7 else 0)
            for i in range(3)
        ]

        if chord_type is None:

            chord_type = self.get_diatonic_quality(degree)

        if chord_type not in self.CHORD_TYPES:
            raise ValueError("Unknown chord type")

        chord_intervals = self.CHORD_TYPES[chord_type]

        base_midi = (
            self.note_to_midi(self.key, self.octave)
            + root_interval
            + octave_shift * 12
        )

        notes = [
            base_midi + interval
            for interval in chord_intervals
        ]

        # Apply inversion.

        inversion %= len(notes)

        for _ in range(inversion):

            notes.append(notes.pop(0) + 12)

        return notes

    def get_diatonic_quality(self, degree):

        if self.scale == "major":

            qualities = {
                1: "major",
                2: "minor",
                3: "minor",
                4: "major",
                5: "major",
                6: "minor",
                7: "diminished"
            }

        else:

            qualities = {
                1: "minor",
                2: "diminished",
                3: "major",
                4: "minor",
                5: "minor",
                6: "major",
                7: "major"
            }

        return qualities[degree]

    def get_chord_name(self, degree, chord_type=None):

        root = self.get_degree(degree)

        if chord_type is None:
            chord_type = self.get_diatonic_quality(degree)

        suffixes = {
            "major": "",
            "minor": "m",
            "diminished": "dim",
            "major7": "maj7",
            "minor7": "m7",
            "dominant7": "7",
            "diminished7": "dim7"
        }

        return root + suffixes[chord_type]