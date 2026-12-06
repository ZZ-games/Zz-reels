#!/usr/bin/env python3
"""Render the same hook in many free voices so the best one can be picked by ear. Output: samples/<name>.mp3"""
import os, sys, subprocess, numpy as np, soundfile as sf
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "kit"))
import render as R

LINES = [("11:59. A text from Theo.", 0.45), ("Don't look at the window.", 0.8),
         ("Problem is... Theo's been asleep for an hour.", 0.4), ("He's right next to me.", 0.55),
         ("So who's holding his phone?", 0.3)]
CANDIDATES = {
    "edge_andrew": {"engine": "edge", "voice": "en-US-AndrewNeural"},
    "edge_andrew_multi": {"engine": "edge", "voice": "en-US-AndrewMultilingualNeural"},
    "edge_brian": {"engine": "edge", "voice": "en-US-BrianNeural"},
    "edge_brian_multi": {"engine": "edge", "voice": "en-US-BrianMultilingualNeural"},
    "edge_christopher": {"engine": "edge", "voice": "en-US-ChristopherNeural"},
    "edge_guy": {"engine": "edge", "voice": "en-US-GuyNeural"},
    "edge_eric": {"engine": "edge", "voice": "en-US-EricNeural"},
    "edge_steffan": {"engine": "edge", "voice": "en-US-SteffanNeural"},
    "edge_roger": {"engine": "edge", "voice": "en-US-RogerNeural"},
    "chatterbox_calm": {"engine": "chatterbox", "exaggeration": 0.4, "cfg_weight": 0.5},
    "chatterbox_tense": {"engine": "chatterbox", "exaggeration": 0.65, "cfg_weight": 0.4},
    "chatterbox_intense": {"engine": "chatterbox", "exaggeration": 0.9, "cfg_weight": 0.3},
    "kokoro_puck": {"engine": "kokoro", "voice": "am_puck"},
}
os.makedirs("samples", exist_ok=True); work = "/tmp/vs"; os.makedirs(work, exist_ok=True)
only = sys.argv[1:]
for name, cfg in CANDIDATES.items():
    if only and not any(o in name for o in only): continue
    try:
        V = R.Voices({"n": cfg}, work); parts = []
        for text, pause in LINES:
            parts += [V.say(text, "n"), np.zeros(int(pause * R.SR), np.float32)]
        a = np.concatenate(parts); a = a / (np.abs(a).max() + 1e-6) * 0.9
        sf.write(f"{work}/{name}.wav", a, R.SR)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{work}/{name}.wav", "-af", "loudnorm=I=-16", "-b:a", "160k", f"samples/{name}.mp3"], check=True)
        print("ok", name)
    except Exception as e:
        print("FAILED", name, e)
