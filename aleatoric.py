#!/usr/bin/env python3

import argparse
import random
import struct
import wave
import math
import sys

SAMPLE_RATE = 48000

# chord loops using scale degrees (1=I, 2=ii, 3=iii, 4=IV, 5=V, 6=vi, 7=vii)
# represented as scale degree indices (0-based: 0=I, 1=ii, 2=iii, 3=IV, 4=V, 5=vi)
CHORD_LOOPS = [
    [0, 3, 1, 4],  # I-IV-ii-V
    [0, 5, 1, 4],  # I-vi-ii-V
    [0, 2, 3, 3],  # I-iii-IV-iv (iv = minor IV, treat as IV here)
    [0, 4, 1, 4],  # I-V-ii-V
    [0, 5, 3, 4],  # I-vi-IV-V
    [3, 0, 5, 3],  # IV-I-vi-IV
    [0, 4, 5, 0],  # I-V-vi-I
    [0, 3, 3, 0],  # I-IV-iv-I
    [3, 4, 0, 0],  # IV-V-I-I
    [5, 3, 0, 4],  # vi-IV-I-V
]

SONG_STRUCTURES = [
    ["A", "A", "B", "B", "C", "C"],   # AABB/CC
    ["A", "B", "A", "B", "C", "D"],   # ABAB/CD
    ["A", "B", "C", "D", "D", "D"],   # AB/CDDD
]

# major scale intervals in semitones from root
MAJOR_SCALE = [0, 2, 4, 5, 7, 9, 11]

# chord tones by scale degree index (within major scale)
# each chord: [root, third, fifth] as indices into MAJOR_SCALE
CHORD_TONES = {
    0: [0, 2, 4],  # I:   1, 3, 5
    1: [1, 3, 5],  # ii:  2, 4, 6
    2: [2, 4, 6],  # iii: 3, 5, 7
    3: [3, 5, 0],  # IV:  4, 6, 1
    4: [4, 6, 1],  # V:   5, 7, 2
    5: [5, 0, 2],  # vi:  6, 1, 3
}

NOTE_NAMES = ["A", "A#", "B", "C", "C#", "D", "D#", "E", "F", "F#", "G", "G#"]

def note_to_freq(midi_note):
    # A4 = midi 69 = 440 Hz
    return 440.0 * (2.0 ** ((midi_note - 69) / 12.0))

def name_to_midi(name, octave):
    idx = NOTE_NAMES.index(name)
    # A0 = midi 21
    return 21 + idx + (octave - 0) * 12

def sawtooth_wave(freq, duration_samples, sample_rate=SAMPLE_RATE):
    samples = []
    phase = 0.0
    phase_inc = freq / sample_rate
    for _ in range(duration_samples):
        # sawtooth: ramps from -1 to 1 over one period
        val = 2.0 * (phase - math.floor(phase + 0.5))
        samples.append(val)
        phase += phase_inc
    return samples

def mix_samples(tracks):
    # mix multiple tracks together and normalize
    if not tracks:
        return []
    length = max(len(t) for t in tracks)
    mixed = [0.0] * length
    for track in tracks:
        for i, s in enumerate(track):
            mixed[i] += s
    # normalize
    peak = max(abs(s) for s in mixed) if mixed else 1.0
    if peak > 0:
        mixed = [s / peak * 0.9 for s in mixed]
    return mixed

def samples_to_int16(samples):
    return [max(-32767, min(32767, int(s * 32767))) for s in samples]

def write_wav(filename, samples):
    int_samples = samples_to_int16(samples)
    with wave.open(filename, 'w') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        data = struct.pack(f"<{len(int_samples)}h", *int_samples)
        wf.writeframes(data)

def play_samples(samples):
    try:
        import sounddevice as sd
        import numpy as np
        arr = np.array(samples_to_int16(samples), dtype=np.int16)
        sd.play(arr, SAMPLE_RATE, blocking=True)
    except ImportError:
        print("sounddevice not available; use --output to write a WAV file.", file=sys.stderr)
        sys.exit(1)

def build_song(args):
    rng = random.Random()

    # pick random key: A3 (midi 57) to A4 (midi 69)
    root_midi = rng.randint(57, 69)
    root_name = NOTE_NAMES[(root_midi - 21) % 12]
    root_octave = (root_midi - 21) // 12
    print(f"Key: {root_name}{root_octave} (midi {root_midi})")

    # pick tempo
    bpm = rng.randint(80, 160)
    print(f"Tempo: {bpm} BPM")

    # pick song structure
    structure = rng.choice(SONG_STRUCTURES)
    print(f"Structure: {''.join(structure)}")

    # assign a chord loop to each unique label
    labels = list(dict.fromkeys(structure))  # unique labels in order
    available_loops = list(range(len(CHORD_LOOPS)))
    rng.shuffle(available_loops)
    label_loop = {}
    for i, label in enumerate(labels):
        label_loop[label] = CHORD_LOOPS[available_loops[i]]
    for label, loop in label_loop.items():
        print(f"  Line {label}: {loop}")

    beats_per_measure = 4
    measures_per_line = 4
    eighth_notes_per_measure = 8
    samples_per_beat = int(SAMPLE_RATE * 60 / bpm)
    samples_per_measure = samples_per_beat * beats_per_measure
    samples_per_eighth = samples_per_measure // eighth_notes_per_measure

    all_tracks = []
    melody_track = []
    bass_track = []

    # get scale semitones for root
    scale_semitones = [root_midi + s for s in MAJOR_SCALE]
    # extend one more octave for notes that go past the 7th
    scale_semitones_ext = scale_semitones + [root_midi + 12 + s for s in MAJOR_SCALE]

    def get_chord_midi_notes(chord_degree):
        # returns the midi notes of the chord tones in the first octave of root
        tone_indices = CHORD_TONES[chord_degree]
        return [scale_semitones[i] for i in tone_indices]

    for label in structure:
        loop = label_loop[label]
        for chord_degree in loop:
            chord_notes = get_chord_midi_notes(chord_degree)

            # melody: 8 eighth notes per measure
            for eighth in range(eighth_notes_per_measure):
                if rng.random() < 0.8:
                    midi = rng.choice(chord_notes)
                else:
                    midi = rng.choice(scale_semitones)
                freq = note_to_freq(midi)
                # slight gap at end of each note to articulate
                note_samples = int(samples_per_eighth * 0.85)
                gap_samples = samples_per_eighth - note_samples
                wave_data = sawtooth_wave(freq, note_samples)
                # apply simple envelope: short attack/release
                attack = min(200, note_samples // 10)
                release = min(400, note_samples // 5)
                for i in range(attack):
                    wave_data[i] *= i / attack
                for i in range(release):
                    wave_data[note_samples - 1 - i] *= i / release
                melody_track.extend([s * 0.5 for s in wave_data])
                melody_track.extend([0.0] * gap_samples)

            # bass: one whole note per measure (chord root, two octaves down)
            if args.bass:
                root_degree = CHORD_TONES[chord_degree][0]
                bass_midi = scale_semitones[root_degree] - 24
                bass_freq = note_to_freq(bass_midi)
                bass_note_samples = int(samples_per_measure * 0.9)
                bass_gap = samples_per_measure - bass_note_samples
                wave_data = sawtooth_wave(bass_freq, bass_note_samples)
                attack = min(500, bass_note_samples // 8)
                release = min(1000, bass_note_samples // 4)
                for i in range(attack):
                    wave_data[i] *= i / attack
                for i in range(release):
                    wave_data[bass_note_samples - 1 - i] *= i / release
                bass_track.extend([s * 0.4 for s in wave_data])
                bass_track.extend([0.0] * bass_gap)

    all_tracks.append(melody_track)
    if args.bass and bass_track:
        all_tracks.append(bass_track)

    return mix_samples(all_tracks)

def main():
    parser = argparse.ArgumentParser(description="Generate aleatoric music.")
    parser.add_argument("--output", metavar="FILENAME.wav",
                        help="Write output to WAV file instead of playing")
    parser.add_argument("--bass", action="store_true",
                        help="Add bass track: chord root as whole note two octaves down")
    args = parser.parse_args()

    samples = build_song(args)

    if args.output:
        write_wav(args.output, samples)
        print(f"Wrote {args.output}")
    else:
        play_samples(samples)

if __name__ == "__main__":
    main()
