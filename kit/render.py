#!/usr/bin/env python3
"""
ZZ Story Reels renderer v2 — free + offline.

episode.json + shot scripts (toon3d / Blender)  ->  polished 1080x1920 MP4:
  multi-voice narration (Kokoro, Piper fallback) · karaoke captions · cold open · title card
  camera moves + handheld sway · reveal swaps · stepped 3D animation · FX
  ambience + tension-driven score + silence-before-the-scare + SFX · choice card · -14 LUFS

Usage: python3 render.py episode.json [--out out.mp4] [--preview]
Schema: ../references/episode-schema.md
"""
import argparse, json, math, os, random, subprocess, sys, wave, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.expanduser("~/.zz-reels")
VOICE_DIR = os.environ.get("ZZ_VOICE_DIR", f"{HOME}/voices")
KOKORO_DIR = os.environ.get("ZZ_KOKORO_DIR", f"{HOME}/kokoro")
FONT_DIR = os.environ.get("ZZ_FONT_DIR", f"{HOME}/fonts")
SR = 44100
rng = np.random.default_rng(7)

# ================================================================ fonts / utils
def find_font(names):
    for root in [FONT_DIR, "/usr/share/fonts"]:
        for dp, _, fs in os.walk(root):
            for f in fs:
                if f in names:
                    return os.path.join(dp, f)
    return None
FONT_BOLD = find_font(["Anton-Regular.ttf"]) or find_font(["ArchivoBlack-Regular.ttf"])
FONT_UI = find_font(["Montserrat[wght].ttf", "Montserrat-Bold.ttf"]) or FONT_BOLD

def font(path, size):
    try:
        f = ImageFont.truetype(path, size)
        try: f.set_variation_by_axes([800])
        except Exception: pass
        return f
    except Exception:
        return ImageFont.load_default()

def ease(t):
    t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)

def hex2rgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

# ================================================================ images
def render_svg(svg_path, w, h):
    import resvg_py
    from io import BytesIO
    png = resvg_py.svg_to_bytes(svg_string=open(svg_path, encoding="utf-8").read(), width=w, height=h)
    return Image.open(BytesIO(bytes(png))).convert("RGB").resize((w, h), Image.LANCZOS)

def render_scene(py_path, w, h, work, samples=24, scale=0.72, t=None):
    """Run a toon3d shot script with Blender (bpy); cache the PNG by content hash (+ chars.py)."""
    rw, rh = int(w * scale) // 2 * 2, int(h * scale) // 2 * 2
    d = os.path.dirname(os.path.abspath(py_path))
    src = open(py_path, encoding="utf-8").read()
    for extra in ("chars.py",):
        p = os.path.join(d, extra)
        if os.path.exists(p): src += open(p, encoding="utf-8").read()
    src += open(os.path.join(HERE, "toon3d.py"), encoding="utf-8").read()
    key = hashlib.md5(f"{src}{rw}x{rh}x{samples}x{t}".encode()).hexdigest()[:14]
    out = os.path.join(work, f"scene_{key}.png")
    if not os.path.exists(out):
        env = dict(os.environ, PYTHONPATH=HERE + os.pathsep + os.environ.get("PYTHONPATH", ""))
        cmd = [sys.executable, py_path, "--out", out, "--w", str(rw), "--h", str(rh), "--samples", str(samples)]
        if t is not None: cmd += ["--t", f"{t:.4f}"]
        r = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=d)
        if not os.path.exists(out):
            sys.exit(f"scene failed: {py_path} t={t}\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}")
    return Image.open(out).convert("RGB").resize((w, h), Image.LANCZOS)

def load_visual(spec, base, W, H, work, quality):
    samples, scale = quality
    if spec.get("scene"):
        return render_scene(os.path.join(base, spec["scene"]), W, H, work, samples, scale)
    if spec.get("png"):
        return Image.open(os.path.join(base, spec["png"])).convert("RGB").resize((W, H), Image.LANCZOS)
    if spec.get("svg"):
        return render_svg(os.path.join(base, spec["svg"]), W, H)
    return Image.new("RGB", (W, H), (0, 0, 0))

# ================================================================ voices
class Voices:
    def __init__(self, cast, work):
        self.cast, self.work = cast, work
        self._kok = None; self._piper = {}

    def _kokoro(self):
        if self._kok is None:
            from kokoro_onnx import Kokoro
            self._kok = Kokoro(f"{KOKORO_DIR}/kokoro-v1.0.onnx", f"{KOKORO_DIR}/voices-v1.0.bin")
            self._vb = np.load(f"{KOKORO_DIR}/voices-v1.0.bin")
        return self._kok

    def _kvoice(self, spec):
        # "am_puck*0.6+am_michael*0.4" -> blended style vector
        if "*" not in spec and "+" not in spec: return spec
        self._kokoro(); acc = None
        for part in spec.split("+"):
            name, _, w = part.partition("*"); w = float(w or 1)
            v = self._vb[name.strip()] * w; acc = v if acc is None else acc + v
        return acc

    def say(self, text, who, speed_mul=1.0, idx=0):
        c = self.cast.get(who) or self.cast.get("narrator") or {"engine": "kokoro", "voice": "am_michael"}
        key = hashlib.md5(json.dumps([text, c, speed_mul]).encode()).hexdigest()[:12]
        path = os.path.join(self.work, f"v_{key}.wav")
        if not os.path.exists(path):
            eng = c.get("engine", "kokoro")
            if eng == "chatterbox":
                self._chatterbox_say(text, c, speed_mul, path)
            elif eng == "edge":
                self._edge_say(text, c, speed_mul, path)
            elif eng == "kokoro" and os.path.exists(f"{KOKORO_DIR}/kokoro-v1.0.onnx"):
                import soundfile as sf
                a, sr = self._kokoro().create(text, voice=self._kvoice(c.get("voice", "am_michael")),
                                              speed=c.get("speed", 1.0) * speed_mul, lang=c.get("lang", "en-us"))
                sf.write(path, a, sr)
            else:
                from piper import PiperVoice, SynthesisConfig
                m = c.get("model", "en-us-ryan-high"); mp = m if m.endswith(".onnx") else f"{VOICE_DIR}/{m}.onnx"
                if mp not in self._piper: self._piper[mp] = PiperVoice.load(mp)
                with wave.open(path, "wb") as wf:
                    self._piper[mp].synthesize_wav(text, wf, syn_config=SynthesisConfig(
                        speaker_id=c.get("speaker"), length_scale=c.get("length_scale", 1.0) / speed_mul))
        a = load_wav(path)
        a = voice_fx(a, c.get("fx"), c.get("pitch", 0.0))
        return a * c.get("gain", 1.0)

def _cb_model():
    global _CB
    try: return _CB
    except NameError:
        from chatterbox.tts import ChatterboxTTS
        _CB = ChatterboxTTS.from_pretrained(device="cpu"); return _CB

def _chatterbox(self, text, c, speed_mul, path):
    """Chatterbox (Resemble AI, MIT): expressive, near-ElevenLabs quality. exaggeration 0.3–0.9 = emotion intensity."""
    import torchaudio
    m = _cb_model()
    kw = dict(exaggeration=c.get("exaggeration", 0.55), cfg_weight=c.get("cfg_weight", 0.45), temperature=c.get("temperature", 0.8))
    if c.get("audio_prompt"): kw["audio_prompt_path"] = c["audio_prompt"]
    wav = m.generate(text, **kw)
    torchaudio.save(path, wav, m.sr)
    rate = c.get("speed", 1.0) * speed_mul
    if abs(rate - 1.0) > 0.01:  # tempo change without pitch change
        tmp = path + ".t.wav"; os.replace(path, tmp)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-filter:a", f"atempo={rate:.3f}", path], check=True); os.remove(tmp)

def _edge(self, text, c, speed_mul, path):
    """Microsoft Edge neural voices via edge-tts (free, no key; unofficial endpoint, needs internet)."""
    import asyncio, edge_tts
    pct = int(round((c.get("speed", 1.0) * speed_mul - 1) * 100))
    comm = edge_tts.Communicate(text, c.get("voice", "en-US-AndrewNeural"), rate=f"{pct:+d}%", pitch=c.get("pitch_hz", "+0Hz"))
    mp3 = path + ".mp3"; asyncio.run(comm.save(mp3))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp3, path], check=True); os.remove(mp3)

Voices._chatterbox_say = _chatterbox
Voices._edge_say = _edge

def load_wav(p):
    import soundfile as sf
    a, sr = sf.read(p, dtype="float32")
    if a.ndim == 2: a = a.mean(1)
    if sr != SR:
        from scipy.signal import resample_poly
        from math import gcd
        g = gcd(SR, sr); a = resample_poly(a, SR // g, sr // g).astype(np.float32)
    idx = np.where(np.abs(a) > 0.01)[0]
    if len(idx): a = a[max(0, idx[0] - 600): idx[-1] + 2500]
    return a / (np.abs(a).max() + 1e-6) * 0.85

def voice_fx(a, fx, pitch):
    if pitch:  # simple resample pitch shift (also changes speed slightly; small values only)
        f = 2 ** (pitch / 12); x = np.arange(0, len(a), f)
        a = np.interp(x, np.arange(len(a)), a).astype(np.float32)
    if fx == "phone":
        a = _hp(_lp(a, 6), 30) * 1.6; a = np.tanh(a * 2) * 0.6
    elif fx == "whisper":   # close, breathy, slightly darker: keep it clean (no noise bed)
        a = _lp(a, 2) * 0.8
    return a

# ================================================================ synth helpers
def _lp(x, k):
    k = max(1, int(k)); return np.convolve(x, np.ones(k) / k, mode="same").astype(np.float32)
def _hp(x, k): return (x - _lp(x, k)).astype(np.float32)
def _env(n, a=0.01, r=0.3):
    e = np.ones(n, np.float32); na, nr = min(n, int(a * SR)), min(n, int(r * SR))
    if na: e[:na] = np.linspace(0, 1, na)
    if nr: e[-nr:] *= np.linspace(1, 0, nr)
    return e
def noise(n): return rng.standard_normal(n).astype(np.float32)
def place(buf, clip, t, gain=1.0):
    i = int(t * SR)
    if i >= len(buf) or i < 0: return
    j = min(len(buf), i + len(clip)); buf[i:j] += clip[: j - i] * gain

def reverb(x, size=0.35, mix=0.18):
    n = int(size * SR); t = np.arange(n) / SR
    ir = noise(n) * np.exp(-t / (size / 5)); ir = _lp(ir, 3); ir /= np.abs(ir).sum() / 4
    wet = np.convolve(x, ir, mode="full")[: len(x)]
    return (x * (1 - mix) + wet * mix).astype(np.float32)

def sfx(name):
    n = lambda s: int(s * SR)
    if name == "whoosh":
        m = n(0.5); x = noise(m); w = np.linspace(0, 1, m)
        return (_lp(x, 40) * (1 - w) + _lp(x, 4) * w * 0.5) * np.sin(np.linspace(0, np.pi, m)) * 0.5
    if name in ("stinger", "hit"):
        m = n(2.0); t = np.arange(m) / SR
        boom = np.sin(2 * np.pi * (55 * np.exp(-t * 1.5)) * t) * np.exp(-t * 1.6)
        hitn = _lp(noise(m), 3) * np.exp(-t * 10) * 0.7
        cl = sum(np.sin(2 * np.pi * f * t) for f in (1100, 1163, 1250, 1390)) / 4 * np.exp(-t * 2.2) * 0.25
        return ((boom + hitn + (cl if name == "stinger" else 0)) * 0.9).astype(np.float32)
    if name == "heartbeat":
        m = n(2.0); out = np.zeros(m, np.float32)
        for st in (0.0, 0.26, 1.0, 1.26):
            k = n(0.2); t = np.arange(k) / SR; b = np.sin(2 * np.pi * 48 * t) * np.exp(-t * 22)
            i = n(st); out[i:i + k] += b[: m - i] * (1 if st in (0, 1.0) else 0.7)
        return out
    if name == "door" or name == "creak":
        m = n(1.4); t = np.arange(m) / SR
        f = 220 + 160 * np.sin(2 * np.pi * 0.8 * t) + 40 * np.sin(2 * np.pi * 9 * t)
        c = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * (rng.random(m) > 0.35)
        return _lp(c.astype(np.float32), 8) * _env(m, 0.1, 0.4) * 0.22
    if name == "tap":  # three taps on glass
        m = n(1.3); out = np.zeros(m, np.float32)
        for st in (0.0, 0.38, 0.76):
            k = n(0.09); t = np.arange(k) / SR
            b = (np.sin(2 * np.pi * 2400 * t) * 0.4 + np.sin(2 * np.pi * 900 * t) + noise(k) * 0.5) * np.exp(-t * 70)
            i = n(st); out[i:i + k] += b
        return out * 0.5
    if name == "knock":
        m = n(1.2); out = np.zeros(m, np.float32)
        for st in (0.0, 0.3, 0.6):
            k = n(0.15); t = np.arange(k) / SR
            b = (np.sin(2 * np.pi * 120 * t) + _lp(noise(k), 6) * 0.8) * np.exp(-t * 35)
            i = n(st); out[i:i + k] += b
        return out * 0.8
    if name == "buzz":  # phone vibrate
        m = n(0.9); t = np.arange(m) / SR
        g = ((t % 0.45) < 0.3).astype(np.float32)
        return (np.sign(np.sin(2 * np.pi * 170 * t)) * 0.3 + np.sin(2 * np.pi * 85 * t)) * g * 0.35
    if name == "breath":
        m = n(1.6); t = np.arange(m) / SR
        return _hp(_lp(noise(m), 5), 60) * (np.sin(np.pi * t / 1.6) ** 2) * 0.35
    if name == "static":
        m = n(0.8); return noise(m) * _env(m, 0.01, 0.2) * 0.22
    if name == "tick":
        m = n(0.06); t = np.arange(m) / SR; return (np.sin(2 * np.pi * 1500 * t) * np.exp(-t * 80)).astype(np.float32) * 0.5
    if name == "rise":
        m = n(2.5); t = np.arange(m) / SR; f = 70 + 500 * (t / 2.5) ** 2
        return (np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.25 + _lp(noise(m), 6) * 0.3) * (t / 2.5) ** 1.5
    if name == "pop":
        m = n(0.12); t = np.arange(m) / SR; return (np.sin(2 * np.pi * (900 - 4000 * t) * t) * np.exp(-t * 40)).astype(np.float32) * 0.5
    if name == "footsteps":
        m = n(2.4); out = np.zeros(m, np.float32)
        for k_, st in enumerate(np.arange(0, 2.3, 0.55)):
            k = n(0.12); t = np.arange(k) / SR
            b = (np.sin(2 * np.pi * 90 * t) + _lp(noise(k), 10)) * np.exp(-t * 30) * (0.6 + 0.1 * k_)
            i = n(st); out[i:i + k] += b[: m - i]
        return out * 0.6
    if name == "glitch":
        m = n(0.35); return (np.sign(np.sin(np.arange(m) * 0.31)) * (rng.random(m) > 0.5)).astype(np.float32) * 0.18
    return np.zeros(1, np.float32)

def ambience(kind, n):
    t = np.arange(n) / SR
    if kind == "room":
        return _lp(noise(n), 80) * 0.25
    if kind == "night":
        bed = _lp(noise(n), 60) * 0.18; out = bed.copy()
        for st in np.arange(0.3, n / SR, 0.9):  # crickets
            if rng.random() < 0.7:
                k = int(0.18 * SR); tt = np.arange(k) / SR
                ch = np.sin(2 * np.pi * 4300 * tt) * (np.sin(2 * np.pi * 30 * tt) > 0) * np.sin(np.pi * tt / 0.18)
                place(out, ch.astype(np.float32), st + rng.random() * 0.3, 0.045)
        return out
    if kind == "wind":
        return _lp(noise(n), 30) * (0.5 + 0.4 * np.sin(2 * np.pi * 0.09 * t)) * 0.5
    if kind == "rain":
        return (_hp(noise(n), 3) * 0.12 + _lp(noise(n), 20) * 0.2)
    if kind == "hum":  # fridge / fluorescent
        return (np.sin(2 * np.pi * 60 * t) * 0.05 + np.sin(2 * np.pi * 120 * t) * 0.03 + _lp(noise(n), 50) * 0.1).astype(np.float32)
    return np.zeros(n, np.float32)

NOTE = {"C": 65.41, "D": 73.42, "E": 82.41, "F": 87.31, "G": 98.0, "A": 110.0, "B": 123.47}
def score(total, tension_curve, silence_mask, key="D", mood="dread"):
    """Tension-driven score: drone + dissonant cluster + pulse that speeds up + shimmer at high tension."""
    n = int(total * SR); t = np.arange(n) / SR; f0 = NOTE.get(key, 73.42)
    T = np.interp(t, *zip(*tension_curve)).astype(np.float32)
    drone = (np.sin(2 * np.pi * f0 * t) + 0.6 * np.sin(2 * np.pi * f0 * 1.5 * t + 1) + 0.4 * np.sin(2 * np.pi * f0 * 0.5 * t)) / 2
    drone *= 0.6 + 0.4 * np.sin(2 * np.pi * 0.07 * t)
    clus = sum(np.sin(2 * np.pi * f0 * 4 * 2 ** (s / 12) * t + s) for s in (0, 1, 6)) / 3
    clus *= (0.5 + 0.5 * np.sin(2 * np.pi * 5.5 * t)) * np.clip(T - 0.35, 0, 1) * 0.7
    shimmer = sum(np.sin(2 * np.pi * f0 * 16 * 2 ** (s / 12) * t) for s in (0, 1, 2)) / 3 * np.clip(T - 0.7, 0, 1) * 0.35
    # pulse whose rate rises with tension (heartbeat feel)
    rate = 0.8 + 1.6 * T; ph = np.cumsum(rate) / SR
    pulse_env = np.exp(-((ph % 1.0) * 9)); pulse = np.sin(2 * np.pi * 45 * t) * pulse_env * np.clip(T - 0.2, 0, 1)
    air = _lp(noise(n), 40) * (0.3 + 0.5 * T)
    out = drone * (0.5 + 0.5 * T) + clus + shimmer + pulse * 0.9 + air * 0.5
    out *= _env(n, 1.2, 1.0)
    out *= silence_mask
    return (out / (np.abs(out).max() + 1e-6) * 0.26).astype(np.float32)

# ================================================================ captions / cards
class Captioner:
    def __init__(self, W, H, pal, s, upper=False):
        self.W, self.H, self.s, self.upper = W, H, s, upper
        self.f = font(FONT_BOLD, int((92 if upper else 86) * s))
        self.white = hex2rgb(pal.get("caption", "#ffffff")); self.hi = hex2rgb(pal.get("highlight", "#ffd400"))
        self.alt = hex2rgb(pal.get("dialogue", "#7fe3ff")); self.emc = hex2rgb(pal.get("emphasis", pal.get("accent", "#ff3b30")))
        self.cache = {}

    def render(self, words, active, dialogue=False, emph=()):
        key = (tuple(words), active, dialogue, tuple(emph))
        if key in self.cache: return self.cache[key]
        s = self.s; pad, stroke, sp = int(14 * s), int(9 * s), int(20 * s)
        words = [w.upper() for w in words] if self.upper else list(words)
        bbs = [self.f.getbbox(w) for w in words]; ws = [b[2] - b[0] for b in bbs]
        maxw = int(self.W * 0.86); lines, cur, cw = [], [], 0
        for i, w in enumerate(ws):
            if cur and cw + sp + w > maxw: lines.append(cur); cur, cw = [], 0
            cur.append(i); cw += (sp if len(cur) > 1 else 0) + w
        if cur: lines.append(cur)
        lh = int(self.f.size * 1.18)
        img = Image.new("RGBA", (self.W, lh * len(lines) + pad * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        base = self.alt if dialogue else self.white
        for li, line in enumerate(lines):
            tw = sum(ws[i] for i in line) + sp * (len(line) - 1); x = (self.W - tw) // 2; y = pad + li * lh
            for i in line:
                col = self.hi if i == active else (self.emc if (emph and emph[i]) else base)
                d.text((x - bbs[i][0], y), words[i], font=self.f, fill=col,
                       stroke_width=stroke, stroke_fill=(0, 0, 0))
                x += ws[i] + sp
        self.cache[key] = img; return img

def chunk_words(words, n=3):
    out, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= n or w.endswith((".", "?", "!", ",", "…")): out.append(cur); cur = []
    if cur: out.append(cur)
    return out

def make_vignette(W, H, strength):
    y, x = np.ogrid[:H, :W]
    d = np.sqrt(((x - W / 2) / (W / 2)) ** 2 + ((y - H / 2) / (H / 2)) ** 2)
    return (1 - strength * np.clip(d - 0.45, 0, 1) ** 1.5).astype(np.float32)[..., None]

def make_grain(W, H, n, amt):
    return [rng.normal(0, amt, (H // 2, W // 2, 1)).astype(np.float32).repeat(2, 0).repeat(2, 1)[:H, :W] for _ in range(n)]

def pill(text, s, fill, fsize=48):
    f = font(FONT_UI, int(fsize * s)); bb = f.getbbox(text)
    w, h = bb[2] - bb[0] + int(50 * s), bb[3] - bb[1] + int(28 * s)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=int(14 * s), fill=fill + (240,), outline=(255, 255, 255), width=int(3 * s))
    d.text(((w - (bb[2] - bb[0])) // 2 - bb[0], (h - (bb[3] - bb[1])) // 2 - bb[1]), text, font=f, fill=(255, 255, 255))
    return img

def title_card(series, part_text, W, s, accent):
    words = series.upper().split()
    lines = [(" ".join(words[:1]), (255, 255, 255)), (" ".join(words[1:]), accent)] if len(words) > 1 else [(series.upper(), accent)]
    lines = [l for l in lines if l[0]]
    lh = int(150 * s * 1.02); p = pill(part_text.upper(), s, accent, 52)
    img = Image.new("RGBA", (W, lh * len(lines) + p.height + int(40 * s)), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    y = 0
    for txt, col in lines:
        size = int(150 * s); ft = font(FONT_BOLD, size)
        while ft.getbbox(txt)[2] - ft.getbbox(txt)[0] > W * 0.9 and size > 40:
            size -= 8; ft = font(FONT_BOLD, size)
        bb = ft.getbbox(txt)
        d.text(((W - (bb[2] - bb[0])) // 2 - bb[0], y - bb[1] + int(8 * s)), txt, font=ft, fill=col, stroke_width=int(10 * s), stroke_fill=(0, 0, 0))
        y += lh
    img.alpha_composite(p, ((W - p.width) // 2, y + int(14 * s)))
    return img

def choice_card(base, ch, W, H, s, pal, progress):
    img = base.filter(ImageFilter.GaussianBlur(int(10 * s))).convert("RGBA")
    img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, 150))); d = ImageDraw.Draw(img)
    fq = font(FONT_BOLD, int(88 * s)); fo = font(FONT_BOLD, int(100 * s)); fs = font(FONT_UI, int(46 * s))
    words = ch["question"].upper().split(); lines, cur = [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if fq.getbbox(t)[2] > W * 0.86 and cur: lines.append(cur); cur = w
        else: cur = t
    lines.append(cur); y = int(H * 0.22)
    for ln in lines:
        bb = fq.getbbox(ln)
        d.text(((W - (bb[2] - bb[0])) // 2 - bb[0], y), ln, font=fq, fill=(255, 255, 255), stroke_width=int(7 * s), stroke_fill=(0, 0, 0))
        y += int(fq.size * 1.2)
    cols = [hex2rgb(pal.get("option_a", "#e63946")), hex2rgb(pal.get("option_b", "#2a7fff"))]
    pop = 1 + 0.06 * math.sin(progress * math.pi * 6) * (1 - progress)
    for k, (lab, txt) in enumerate((("A", ch["a"]), ("B", ch["b"]))):
        bw, bh = int(W * 0.8 * pop), int(200 * s * pop); x0 = (W - bw) // 2; y0 = int(H * (0.47 + 0.15 * k))
        d.rounded_rectangle([x0 + int(10 * s), y0 + int(12 * s), x0 + bw + int(10 * s), y0 + bh + int(12 * s)], radius=int(34 * s), fill=(0, 0, 0, 255))
        d.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=int(34 * s), fill=cols[k] + (255,), outline=(255, 255, 255), width=int(6 * s))
        t = f"{lab}  {txt.upper()}"; bb = fo.getbbox(t)
        note = ch.get("a_note" if k == 0 else "b_note")
        ty = y0 + (bh - (bb[3] - bb[1])) // 2 - bb[1] - (int(22 * s) if note else 0)
        d.text(((W - (bb[2] - bb[0])) // 2 - bb[0], ty), t, font=fo, fill=(255, 255, 255), stroke_width=int(5 * s), stroke_fill=(0, 0, 0))
        if note:
            fn = font(FONT_UI, int(36 * s)); nb = fn.getbbox(note)
            d.text(((W - (nb[2] - nb[0])) // 2 - nb[0], y0 + bh - int(56 * s)), note, font=fn, fill=(255, 255, 255))
    cta = ch.get("cta", "COMMENT A OR B"); bb = fs.getbbox(cta)
    d.text(((W - (bb[2] - bb[0])) // 2 - bb[0], int(H * 0.81)), cta, font=fs, fill=(255, 255, 255), stroke_width=int(3 * s), stroke_fill=(0, 0, 0))
    bx0, bx1, by = int(W * 0.15), int(W * 0.85), int(H * 0.86)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(layer).rounded_rectangle([bx0, by, bx1, by + int(18 * s)], radius=int(9 * s), fill=(255, 255, 255, 70))
    img.alpha_composite(layer); fw = int((bx1 - bx0) * max(0.0, 1 - progress))
    if fw > int(18 * s):
        ImageDraw.Draw(img).rounded_rectangle([bx0, by, bx0 + fw, by + int(18 * s)], radius=int(9 * s), fill=hex2rgb(pal.get("highlight", "#ffd400")) + (255,))
    return img.convert("RGB")

# ================================================================ camera
def cam_box(kind, p, seed, IW, IH, over, sway, tt):
    e = ease(p); cx, cy, z = 0.5, 0.5, 1.0; r = random.Random(seed)
    if kind == "push_in": z = 1.0 + 0.14 * e
    elif kind == "slow_push": z = 1.0 + 0.07 * e
    elif kind == "pull_out": z = 1.14 - 0.14 * e
    elif kind == "pan_left": cx = 0.58 - 0.16 * e; z = 1.08
    elif kind == "pan_right": cx = 0.42 + 0.16 * e; z = 1.08
    elif kind == "tilt_up": cy = 0.58 - 0.16 * e; z = 1.08
    elif kind == "tilt_down": cy = 0.42 + 0.16 * e; z = 1.08
    elif kind == "crash_zoom": z = 1.0 + 0.32 * ease(min(1, p * 5))
    elif kind == "drift": cx = 0.5 + 0.03 * math.sin(p * 3 + r.random() * 6); cy = 0.5 + 0.02 * math.cos(p * 2.3); z = 1.05
    else: z = 1.02
    if sway:  # handheld breathing sway
        cx += sway * 0.006 * math.sin(tt * 1.3 + seed) + sway * 0.003 * math.sin(tt * 3.1)
        cy += sway * 0.008 * math.sin(tt * 0.9 + seed * 2) + sway * 0.003 * math.cos(tt * 2.7)
        z += sway * 0.01
    bw, bh = IW / (over * z), IH / (over * z)
    x0 = min(max(0, cx * IW - bw / 2), IW - bw); y0 = min(max(0, cy * IH - bh / 2), IH - bh)
    return (x0, y0, x0 + bw, y0 + bh)

# ================================================================ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episode"); ap.add_argument("--out"); ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--preview", action="store_true")
    a = ap.parse_args()
    ep = json.load(open(a.episode)); base = os.path.dirname(os.path.abspath(a.episode))
    W, H, fps = (540, 960, 15) if a.preview else (1080, 1920, a.fps)
    s = W / 1080
    out = a.out or os.path.join(base, f"part{ep.get('part', 1)}{'_preview' if a.preview else ''}.mp4")
    work = os.path.join(base, ".build"); os.makedirs(work, exist_ok=True)
    pal = ep.get("palette", {}); accent = hex2rgb(pal.get("accent", "#e3262e"))
    narrator = ep.get("narrator", "narrator")
    cast = ep.get("cast", {"narrator": {"engine": "kokoro", "voice": "am_michael", "speed": 0.95}})
    V = Voices(cast, work)
    quality = (ep.get("samples", 10 if a.preview else 24), ep.get("scene_scale", 0.6 if a.preview else 0.72))

    # ---- timeline -------------------------------------------------
    t = 0.12; timeline = []; narr = []; sfx_ev = []; silence = []; tension_pts = [(0.0, 0.25)]
    cold = ep.get("cold_open")
    if cold:
        cs = ep["shots"][cold["shot"]]; cd = cold.get("seconds", 1.3)
        timeline.append(dict(i=-1, start=0.0, end=cd, words=[], shot=dict(cs, camera="crash_zoom", fx=["glitch", "shake"], sfx=[]), cold=True))
        sfx_ev += [("stinger", 0.02, 0.8), ("glitch", 0.0, 0.7)]
        if cold.get("line"):
            au = V.say(cold["line"], cold.get("who", narrator)); narr.append((0.1, au, cold.get("who", narrator)))
        t = cd + 0.35; silence.append((cd, t))  # black beat after the flash
        timeline.append(dict(i=-2, start=cd, end=t, words=[], shot={"black": True}, cold=True))
    for si, sh in enumerate(ep["shots"]):
        st = t; words_t = []
        t += sh.get("beat", 0.0)  # silent beat before the lines
        # group consecutive lines by the same speaker into one utterance (much more natural prosody);
        # a line with an explicit "pause" >= 0.6 or a different speaker / speed starts a new utterance
        groups = []
        for line in sh.get("lines", []):
            if isinstance(line, str): line = {"say": line}
            who = line.get("who", narrator)
            g = groups[-1] if groups else None
            if (ep.get("merge_lines", False) and g and g["who"] == who and g["speed"] == line.get("speed", 1.0)
                    and g["last_pause"] < 0.6 and not line.get("pause_before")):
                g["lines"].append(line)
            else:
                g = {"who": who, "speed": line.get("speed", 1.0), "lines": [line], "pause_before": line.get("pause_before", 0.0)}
                groups.append(g)
            g["last_pause"] = line.get("pause", ep.get("line_pause", 0.38))
        for li, g in enumerate(groups):
            who = g["who"]; t += g["pause_before"]
            text = " ".join(l["say"].replace("*", "") for l in g["lines"])
            au = V.say(text, who, g["speed"], li)
            d = len(au) / SR; narr.append((t, au, who))
            cap, emph = [], []
            for l in g["lines"]:
                ws_ = l.get("caption", l["say"]).replace("...", "…").split()
                emph += [w.startswith("*") or w.rstrip(".,!?…").endswith("*") for w in ws_]
                cap += [w.replace("*", "") for w in ws_]
            # timing weights: characters + extra for punctuation pauses
            def wt(w):
                x = len(w) + 2
                if w.endswith(("…", "...")): x += 9
                elif w.endswith((".", "?", "!")): x += 6
                elif w.endswith((",", ":")): x += 3
                return x
            wts = np.array([wt(w) for w in cap], float); wts /= wts.sum(); acc = t
            for w, f, em in zip(cap, wts, emph):
                words_t.append((w, acc, acc + f * d, who != narrator, em)); acc += f * d
            t += d + g["last_pause"] + sh.get("gap", 0.1)
        dur = max(sh.get("min", 1.6), t - st + sh.get("hold", 0.2))
        t = st + dur
        for ev in sh.get("sfx", []):
            if isinstance(ev, str): ev = {"name": ev}
            sfx_ev.append((ev["name"], st + ev.get("at", 0.0), ev.get("gain", 0.9)))
        if sh.get("silence"): silence.append((st, t))
        tension_pts.append((st + 0.01, sh.get("tension", min(1.0, 0.3 + 0.08 * si))))
        timeline.append(dict(i=si, start=st, end=t, words=words_t, shot=sh))
    ch = ep.get("choice"); ch_start = t
    if ch:
        sfx_ev += [("rise", max(0, t - 2.2), 0.55), ("pop", t, 0.8)]
        au = V.say(ch.get("say", f"{ch['question']} Comment below."), ch.get("who", narrator))
        narr.append((t + 0.25, au, ch.get("who", narrator)))
        total = t + max(ch.get("seconds", 4.0), len(au) / SR + 1.8)
        for k in range(int(total - t)): sfx_ev.append(("tick", t + 1 + k, 0.5))
    else:
        total = t + 0.8
    tension_pts.append((total, 0.4))
    print(f"timeline: {len([x for x in timeline if x['i'] >= 0])} shots, {total:.1f}s")

    # ---- visuals ---------------------------------------------------
    over = 1.18; IW, IH = int(W * over) // 2 * 2, int(H * over) // 2 * 2
    imgs = {}
    for tl in timeline:
        sh = tl["shot"]
        if sh.get("black"): continue
        key = tl["i"] if tl["i"] >= 0 else ep["cold_open"]["shot"]
        if key not in imgs:
            entry = {"main": load_visual(sh, base, IW, IH, work, quality), "variants": [], "anim": []}
            for v in sh.get("variants", []):
                entry["variants"].append((v.get("at", 1.0), load_visual(v, base, IW, IH, work, quality), v.get("flash", True)))
            an = sh.get("anim")
            if an and sh.get("scene"):
                nfr = an.get("frames", 8); aq = (max(6, quality[0] // 2), quality[1] * 0.85)
                for k in range(nfr):
                    entry["anim"].append(render_scene(os.path.join(base, sh["scene"]), IW, IH, work, aq[0], aq[1], t=k / max(1, nfr - 1)))
            imgs[key] = entry
            print(f"  shot {key} ready")
    hudv = None
    for tl in timeline:
        if tl["i"] >= 0 and tl["shot"].get("hud"): hudv = tl["shot"]["hud"]
        tl["hud"] = hudv if tl["i"] >= 0 else None
    hud_font = font(FONT_UI, int(44 * s)); hud_cache = {}
    def hud_draw(frame, tl):
        v = tl.get("hud")
        if not v: return
        if v not in hud_cache:
            bb = hud_font.getbbox(v); w, h = bb[2] - bb[0] + int(44 * s), bb[3] - bb[1] + int(26 * s)
            im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
            d.rounded_rectangle([0, 0, w - 1, h - 1], radius=int(12 * s), fill=(0, 0, 0, 170), outline=accent + (255,), width=int(3 * s))
            d.text(((w - (bb[2] - bb[0])) // 2 - bb[0], (h - (bb[3] - bb[1])) // 2 - bb[1]), v, font=hud_font, fill=(255, 255, 255))
            hud_cache[v] = im
        frame.alpha_composite(hud_cache[v], (int(36 * s), int(110 * s)))
    vign = make_vignette(W, H, pal.get("vignette", 0.65)); grains = make_grain(W, H, 6, pal.get("grain", 6))
    cap = Captioner(W, H, pal, s, ep.get("caption_case", "sentence") == "upper")
    title = title_card(ep.get("series", ""), ep.get("hook_text", f"PART {ep.get('part', 1)}"), W, s, accent)
    recap = pill(ep["recap"], s, (20, 20, 20), 40) if ep.get("recap") else None
    first_main = [x for x in timeline if x["i"] >= 0]
    title_t0 = first_main[min(ep.get("title_shot", 0), len(first_main) - 1)]["start"]
    sway_default = ep.get("sway", 1.0)

    vid_tmp = os.path.join(work, "video.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "26" if a.preview else "21", "-maxrate", "6M", "-bufsize", "12M",
                           "-g", str(fps * 2), "-pix_fmt", "yuv420p", vid_tmp], stdin=subprocess.PIPE)
    last = None; rnd = random.Random(3)
    for fi in range(int(total * fps)):
        tt = fi / fps
        if ch and tt >= ch_start:
            ff.stdin.write(np.asarray(choice_card(last, ch, W, H, s, pal, (tt - ch_start) / (total - ch_start))).tobytes()); continue
        tl = next((x for x in timeline if x["start"] <= tt < x["end"]), timeline[-1]); sh = tl["shot"]
        if sh.get("black"):
            frame = Image.new("RGBA", (W, H), (0, 0, 0, 255))
            ws = tl["words"]
            if ws:
                idx = next((i for i, w in enumerate(ws) if w[1] <= tt < w[2] + 0.15), None)
                if idx is not None:
                    chunks = chunk_words([w[0] for w in ws], ep.get("caption_words", 3)); c0 = 0
                    for c in chunks:
                        if c0 <= idx < c0 + len(c):
                            ci = cap.render(c, idx - c0, ws[idx][3], [w[4] for w in ws[c0:c0 + len(c)]])
                            frame.alpha_composite(ci, ((W - ci.width) // 2, int(H * 0.5) - ci.height // 2)); break
                        c0 += len(c)
            hud_draw(frame, tl)
            frame = frame.convert("RGB"); last = last or frame
            ff.stdin.write(np.asarray(frame).tobytes()); continue
        key = tl["i"] if tl["i"] >= 0 else ep["cold_open"]["shot"]; E = imgs[key]
        loc = tt - tl["start"]; p = loc / max(0.01, tl["end"] - tl["start"])
        src = E["main"]; flash_on = False
        if E["anim"]:
            an = sh["anim"]; afps = an.get("fps", 8); start = an.get("at", 0.0); k = int((loc - start) * afps)
            if loc >= start:
                k = k % len(E["anim"]) if an.get("loop") else min(k, len(E["anim"]) - 1); src = E["anim"][k]
        for at, vimg, fl in E["variants"]:
            if loc >= at:
                src = vimg
                if fl and loc - at < 0.07: flash_on = True
        box = cam_box(sh.get("camera", "push_in"), p, key, IW, IH, over, sh.get("sway", sway_default), tt)
        if sh.get("punch_at") is not None and loc >= sh["punch_at"]:  # instant punch-in = a "new cut" pattern interrupt
            cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2 - (box[3] - box[1]) * sh.get("punch_y", 0.0)
            bw, bh = (box[2] - box[0]) / 1.22, (box[3] - box[1]) / 1.22
            box = (max(0, cx - bw / 2), max(0, cy - bh / 2), max(0, cx - bw / 2) + bw, max(0, cy - bh / 2) + bh)
        fx = sh.get("fx", [])
        if "shake" in fx:
            amp = 9 * s * over; dx, dy = rnd.uniform(-amp, amp), rnd.uniform(-amp, amp); box = (box[0] + dx, box[1] + dy, box[2] + dx, box[3] + dy)
        arr = np.asarray(src.transform((W, H), Image.EXTENT, box, Image.BILINEAR)).astype(np.float32)
        if "flicker" in fx: arr *= 0.5 if rnd.random() < 0.1 else (0.9 + 0.1 * rnd.random())
        if "red_pulse" in fx: arr[..., 0] += 35 * (0.5 + 0.5 * math.sin(tt * 6))
        if "glitch" in fx and rnd.random() < 0.3:
            arr[..., 0] = np.roll(arr[..., 0], rnd.randint(-int(30 * s), int(30 * s)), axis=1)
        if "dark" in fx: arr *= 0.72
        if "breathe" in fx: arr *= 0.88 + 0.12 * math.sin(tt * 2.2)
        if (loc < 0.06 and tl["i"] > 0 and sh.get("flash", False)) or flash_on:
            arr = arr * 0.35 + 255 * 0.65
        if loc < 0.12 and tl["i"] >= 0 and not sh.get("flash", False):  # quick dip-from-black between shots
            arr *= 0.4 + 0.6 * (loc / 0.12)
        arr = arr * vign + grains[fi % len(grains)]
        frame = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
        ws = tl["words"]
        if ws:
            idx = next((i for i, w in enumerate(ws) if w[1] <= tt < w[2] + 0.15), None)
            if idx is not None:
                chunks = chunk_words([w[0] for w in ws], ep.get("caption_words", 3)); c0 = 0
                for c in chunks:
                    if c0 <= idx < c0 + len(c):
                        ci = cap.render(c, idx - c0, ws[idx][3], [w[4] for w in ws[c0:c0 + len(c)]])
                        age = tt - ws[c0][1]; sc = 1 + 0.1 * max(0, 1 - age / 0.12)
                        if sc != 1: ci = ci.resize((int(ci.width * sc), int(ci.height * sc)), Image.BILINEAR)
                        frame.alpha_composite(ci, ((W - ci.width) // 2, int(H * sh.get("caption_y", ep.get("caption_y", 0.5))) - ci.height // 2)); break
                    c0 += len(c)
        hud_draw(frame, tl)
        lt = tt - title_t0
        if 0 <= lt < 2.6 and tl["i"] >= 0:
            al = min(1, lt / 0.15) * (1 if lt < 2.3 else max(0, 1 - (lt - 2.3) / 0.3))
            b = title.copy(); b.putalpha(b.getchannel("A").point(lambda v: int(v * al)))
            ty = int(H * ep.get("title_y", 0.25)) - title.height // 2; frame.alpha_composite(b, (0, ty))
            if recap is not None and lt > 0.3:
                frame.alpha_composite(recap, ((W - recap.width) // 2, ty + title.height + int(12 * s)))
        frame = frame.convert("RGB"); last = frame
        ff.stdin.write(np.asarray(frame).tobytes())
    ff.stdin.close(); ff.wait()

    # ---- audio -----------------------------------------------------
    n = int((total + 0.6) * SR)
    voice = np.zeros(n, np.float32)
    for st, au, who in narr: place(voice, au, st)
    if ep.get("voice_reverb", 0.0): voice = reverb(voice, 0.3, ep["voice_reverb"])
    sil = np.ones(n, np.float32)
    for a0, a1 in silence:
        i0, i1 = int(a0 * SR), int(a1 * SR); sil[i0:i1] = 0.0
    sil = _lp(sil, int(0.25 * SR))
    music = ep.get("music", {})
    bed = score(total + 0.6, tension_pts, sil, music.get("key", "D"), music.get("mood", "dread"))
    amb = np.zeros(n, np.float32)
    for tl in timeline:
        kind = tl["shot"].get("amb", ep.get("amb", "room"))
        a0, a1 = int(tl["start"] * SR), int(tl["end"] * SR)
        if a1 > a0: amb[a0:a1] += ambience(kind, a1 - a0) * _env(a1 - a0, 0.08, 0.08)
    fxb = np.zeros(n, np.float32)
    for name, at, g in sfx_ev: place(fxb, sfx(name), at, g)
    env = _lp(np.abs(voice), int(0.25 * SR)); duck = 1 - 0.5 * np.clip(env * 7, 0, 1)
    mix = voice + bed * duck * music.get("gain", 1.0) + amb * ep.get("amb_gain", 0.6) + fxb * 0.75
    pk = np.abs(mix).max() + 1e-6
    mix = mix / pk * 0.95 if pk > 0.95 else mix          # clean peak normalise; loudnorm does the rest
    wav_tmp = os.path.join(work, "audio.wav")
    with wave.open(wav_tmp, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())
    # two-pass loudness normalisation to -14 LUFS (Instagram/TikTok target)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", wav_tmp, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    try:
        js = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
        ln = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:"
              f"measured_LRA={js['input_lra']}:measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true")
    except Exception:
        ln = "loudnorm=I=-14:TP=-1.5:LRA=11"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vid_tmp, "-i", wav_tmp, "-af", ln,
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2", "-shortest", "-movflags", "+faststart", out], check=True)
    print(json.dumps({"out": out, "duration": round(total, 2), "shots": len(ep["shots"])}))

if __name__ == "__main__":
    main()
