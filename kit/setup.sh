#!/usr/bin/env bash
# One-time setup for ZZ Story Reels. Free, offline after this runs.
# Installs: piper-tts (narration), resvg-py (SVG rendering), numpy, pillow.
# Downloads: Piper voices (GitHub releases) + Anton/Montserrat fonts (Google Fonts repo).
set -e
V="${ZZ_VOICE_DIR:-$HOME/.zz-reels/voices}"; F="${ZZ_FONT_DIR:-$HOME/.zz-reels/fonts}"
mkdir -p "$V" "$F"
pip install -q --break-system-packages kokoro-onnx soundfile scipy edge-tts piper-tts resvg-py numpy pillow bpy 2>/dev/null || pip install -q kokoro-onnx soundfile scipy edge-tts piper-tts resvg-py numpy pillow bpy
command -v ffmpeg >/dev/null || { echo "ffmpeg missing: install it (apt/brew) or pip install imageio-ffmpeg"; exit 1; }

# Kokoro (main voices: natural, expressive, free; ~350 MB from GitHub releases)
K="${ZZ_KOKORO_DIR:-$HOME/.zz-reels/kokoro}"; mkdir -p "$K"
KREL=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
for f in kokoro-v1.0.onnx voices-v1.0.bin; do [ -f "$K/$f" ] || curl -sSL -o "$K/$f" "$KREL/$f"; done

# Piper (fallback voices)
REL=https://github.com/rhasspy/piper/releases/download/v0.0.2
# ryan-high = deep male narrator (default). libritts-high = 904 speakers (pick with "speaker").
# kathleen-low = female US. southern_english_female-low = female UK.
# Set ZZ_VOICES to choose (space separated). Default: just the narrator, to keep setup fast.
for voice in ${ZZ_VOICES:-en-us-ryan-high}; do
  if [ ! -f "$V/$voice.onnx" ]; then
    echo "voice: $voice"
    curl -sSL "$REL/voice-$voice.tar.gz" | tar xz -C "$V"
  fi
done
rm -f "$V/MODEL_CARD"

GF=https://raw.githubusercontent.com/google/fonts/main/ofl
[ -f "$F/Anton-Regular.ttf" ] || curl -sSL -o "$F/Anton-Regular.ttf" "$GF/anton/Anton-Regular.ttf"
[ -f "$F/Montserrat[wght].ttf" ] || curl -sSL -o "$F/Montserrat[wght].ttf" "$GF/montserrat/Montserrat%5Bwght%5D.ttf"
echo "ZZ Story Reels ready. Voices in $V, fonts in $F"
