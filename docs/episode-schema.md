# episode.json schema (input to scripts/render.py v2)

Full worked example: `assets/examples/sleepover-p1/episode.json`.

```jsonc
{
  "series": "The Sleepover",            // title card: first word white, rest red
  "part": 1,
  "genre": "horror",
  "hook_text": "PART 1",                // red pill under the title ("PART 6 - FINAL" for finales)
  "recap": "YOU CHOSE: WAKE THEO",      // optional, from Part 2 on
  "narrator": "noah",                   // which cast member speaks plain-string lines
  "cast": {
    "noah": {"engine": "kokoro", "voice": "am_puck*0.6+am_michael*0.4", "speed": 0.9},
    "theo": {"engine": "kokoro", "voice": "am_fenrir", "speed": 0.8, "fx": "whisper", "gain": 0.9}
    // engine "piper": {"engine": "piper", "model": "en-us-ryan-high", "speaker": null, "length_scale": 1.0}
    // optional per voice: "fx": "phone" | "whisper", "pitch": semitones (small), "gain"
  },
  "palette": {"accent": "#e3262e", "highlight": "#ffd400", "dialogue": "#8fe6ff",
              "option_a": "#e3262e", "option_b": "#1d6fe0", "vignette": 0.7, "grain": 6},
  "music": {"key": "D", "gain": 1.0},   // score is generated from the shots' "tension" values
  "amb": "room",                        // default ambience: room | night | wind | rain | hum | none
  "cold_open": {"shot": 8, "seconds": 1.3},   // flash of shot index 8 before the title
  "caption_case": "sentence", "caption_words": 3, "caption_y": 0.5, "title_y": 0.25,
  "sway": 1.0,                          // handheld camera sway (0 = locked off)
  "samples": 24, "scene_scale": 0.72,   // Blender quality
  "shots": [
    {
      "scene": "shots/01.py",           // toon3d script (or "png": ..., "svg": ...)
      "camera": "slow_push",            // push_in | slow_push | pull_out | pan_left | pan_right | tilt_up | tilt_down | crash_zoom | drift | static
      "tension": 0.2,                   // 0..1, drives the score
      "beat": 0.0,                      // silent seconds before the first line
      "silence": false,                 // drop the music for this shot (pre-scare)
      "amb": "room",
      "fx": [],                         // shake | flicker | red_pulse | glitch | dark | breathe
      "flash": false,                   // white flash on the cut into this shot (use for reveals)
      "sfx": ["buzz", {"name": "tap", "at": 0.2, "gain": 0.9}],
      "variants": [{"scene": "shots/01b.py", "at": 2.4, "flash": true}],   // swap the image mid-shot
      "anim": {"frames": 8, "fps": 4, "at": 0.5, "loop": false},          // script reads toon3d.T (0..1)
      "caption_y": 0.62,                // per-shot caption height override
      "hold": 0.35, "min": 1.8, "gap": 0.22,
      "lines": [
        "Plain string = narrator line.",
        {"say": "It says...", "pause": 0.6},
        {"say": "Noah... don't let him in.", "who": "theo", "speed": 0.9, "pause_before": 0.3,
         "caption": "optional different caption text"}
      ]
    }
  ],
  "choice": {"question": "Wake Theo, or run to his parents?",
             "say": "Do I wake Theo... or run to his parents? Comment A or B.",
             "a": "Wake Theo", "b": "Get parents", "seconds": 4.5, "cta": "COMMENT A OR B"},
  "caption": "Instagram caption (used by the posting step)"
}
```

Notes
- Typical cost: about 45 s per unique shot at final quality, plus about 20 s per animation frame. 10 shots ≈ 10–12 min.
  Everything is cached in `.build/`, so changing only text or audio re-renders in ~2 min.
- `--preview` = 540×960, 15 fps, low samples (~3 min). Always preview, check frames, then render the final.
- Write numbers the way they should be spoken; Kokoro reads "11:58" correctly.
