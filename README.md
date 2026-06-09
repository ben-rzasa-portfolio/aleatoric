# Aleatoric music generator

Ben Rzasa

## What was done

Wrote `aleatoric.py`, a Python program that generates aleatoric music using 
randomly chosen structure, chord loops, key, and tempo

The program picked a random song structure from three options (`AABB/CC`, 
`ABAB/CD`, `AB/CDDD`), assigned a distinct chord loop from a pool of ten to each 
unique line label, chose a random key in A3–A4, and chose a tempo between 80 and 
160 BPM. Melody was generated as eighth notes — 80% chance of a chord tone, 20% 
chance of any major scale note — rendered as sawtooth waves with a short 
attack/release envelope. A bass track (whole-note chord root two octaves down) 
was implemented as the `--bass` bonus

Output defaulted to playback via `sounddevice`; `--output FILENAME.wav` wrote a 
mono 48000 sps 16-bit WAV file

## How it went

Straightforward overall. The trickiest part was mapping scale degree indices 
to actual MIDI note numbers consistently across the chord tone and melody 
generation logic. Envelope shaping (short attack/release per note) 
was needed to avoid harsh clicks between notes

## What is still to be done

- `--harmony`: play the nearest chord tone below each melody note
- `--rhythm`: random per-section note patterns instead of fixed eighth notes
- `--drums`: white-noise percussion track
- `--midi`: MIDI controller output via `mido`/`python-rtmidi`

## Usage

```
python3 aleatoric.py                        # play on speaker
python3 aleatoric.py --output ALEATORIC.wav # write WAV
python3 aleatoric.py --bass --output ALEATORIC.wav  # with bass track
```

## Terminal output from successful run to file and to speakers (could hear)
```sh
[01:06:19]  pwsh master                                                                                  622ms
 ~\..\aleatoric
❯ pip install sounddevice
Defaulting to user installation because normal site-packages is not writeable
Collecting sounddevice
  Downloading sounddevice-0.5.5-py3-none-win_amd64.whl.metadata (1.4 kB)
Collecting cffi (from sounddevice)
  Downloading cffi-2.0.0-cp312-cp312-win_amd64.whl.metadata (2.6 kB)
Collecting pycparser (from cffi->sounddevice)
  Downloading pycparser-3.0-py3-none-any.whl.metadata (8.2 kB)
Downloading sounddevice-0.5.5-py3-none-win_amd64.whl (365 kB)
Downloading cffi-2.0.0-cp312-cp312-win_amd64.whl (183 kB)
Downloading pycparser-3.0-py3-none-any.whl (48 kB)
Installing collected packages: pycparser, cffi, sounddevice
Successfully installed cffi-2.0.0 pycparser-3.0 sounddevice-0.5.5

[notice] A new release of pip is available: 24.3.1 -> 26.1.2
[notice] To update, run: C:\Users\beanr\AppData\Local\Microsoft\WindowsApps\PythonSoftwareFoundation.Python.3.12_qbz5n2kfra8p0\python.exe -m pip install --upgrade pip

[01:06:25]  pwsh master                                                                                 1.796s
 ~\..\aleatoric
❯ python aleatoric.py --output .\ALEATORIC.wav
Key: F#3 (midi 66)
Tempo: 150 BPM
Structure: ABABCD
  Line A: [0, 4, 1, 4]
  Line B: [3, 0, 5, 3]
  Line C: [0, 3, 1, 4]
  Line D: [0, 5, 1, 4]
Wrote .\ALEATORIC.wav

[01:06:49]  pwsh master                                                                                  846ms
 ~\..\aleatoric
❯ python aleatoric.py
Key: A#3 (midi 58)
Tempo: 124 BPM
Structure: AABBCC
  Line A: [0, 4, 1, 4]
  Line B: [5, 3, 0, 4]
  Line C: [0, 3, 3, 0]

[01:07:47]  pwsh master                                                                                48.156s
 ~\..\aleatoric
❯
```

Requires: `sounddevice` for playback (WAV output has no extra dependencies 
beyond the standard library)
