# Writing for suspense and retention (read before scripting every part)

Target: **50–65 s per part, 10–12 shots**, a fast spoken pace (Kokoro speed ~1.1).
Instagram ranks Reels on watch time and completion first, then DM sends, then likes. Most viewers decide in the
first 3 seconds, so the opening carries the whole video.

## The 8 retention rules (tools/validate.py enforces the starred ones)
1. ★ **Speech in the first second.** The first shot has a spoken line. Videos where speech starts within 3 s hold better.
2. ★ **Never self-introduce.** No "My name's Noah", "Hi, I'm…". The reference creators never do it. The lead's name is
   revealed by *another character* ("Noah… don't let him in."), which doubles as a payoff.
3. ★ **Cold open on the scariest image** (0.9 s flash), then land *in the middle of the danger*. No scene-setting first.
4. **Open a curiosity gap in the first 5 s** and hold it to the end: an impossible fact the viewer must resolve
   ("Theo's been asleep for an hour… so who's holding his phone?").
5. ★ **A running counter on screen** (`hud`: a clock, floor number, rule number, days left). It turns the series into a game with an end.
6. **A new beat every 3–5 s**: a cut, a `punch_at` zoom, a phone buzz, a reveal. Never let one image sit with nothing changing.
7. ★ **Twist before the choice, so the safe option is unclear**, plus ★ a risk note on each option (`a_note`, `b_note`).
   Split comments = more comments = more reach.
8. ★ **Close with the call to action**: "Comment A or B. Part 2 tomorrow." Part 2+ opens with the vote result
   (`recap: "68% SAID: WAKE THEO"`) in the first second.

## Hook bank (first line, pick a pattern, never reuse the exact line)
- **Impossible message**: "11:59. A text from Theo. *Don't look at the window.*" (but Theo is asleep / dead / you have no signal)
- **Wrong detail**: "The bus has been driving for an hour. We haven't passed a single car."
- **Rule broken**: "Rule 4: never answer if it knocks twice. It just knocked twice."
- **Countdown**: "I have nine minutes before the doors lock. I just found out why."
- **Someone who shouldn't be there**: "Mom's been home all night. So who's in the kitchen?"
- **The ending first**: "By 12:03 there were only three of us left."
- **Direct dare**: "Don't pause this. Look at the window behind me."
Test: read the first sentence alone. If it doesn't raise a question you need answered, rewrite it.

## Voice and point of view
- The **protagonist narrates in first person** ("I"), present tense, like inner monologue: "I know I shouldn't. But I look anyway."
  Default protagonist: **Noah**. He never says his own name; another character says it.
- Other characters speak in their own voice through `"who"`. Dialogue captions show in cyan automatically.
  Use `"fx": "whisper"` for sleep-talk or creepy whispers and `"fx": "phone"` for calls and voicemails.
- Kokoro voices (free): best male voices are `am_puck` (Noah, default, speed 1.1), `am_michael`, `am_fenrir`;
  best female are `af_heart`, `af_bella`, `af_nicole`. Use single voices, not blends (blends sound muddier). Speed 1.05–1.15:
  slow narration loses viewers. Keep each character's voice fixed for the whole series.
- Consecutive lines by the same speaker are read as one natural utterance. Only a `pause` of 0.6 s or more
  (or a different speaker) splits them. Use long pauses rarely: once or twice per part, right before the scariest words.

## Pacing toolkit (episode.json)
| Tool | Field | Use it for |
|---|---|---|
| Cold open | `"cold_open": {"shot": N}` | 1.3 s flash of the scariest shot before the title. Hooks the scroll. |
| Silent beat | shot `"beat": 0.4–1.0` | A held breath before the line lands. |
| Pause | line `"pause"` / `"pause_before"` | Dramatic gaps: "It says…" [0.6 s] "don't look at the window." |
| Slower read | line `"speed": 0.85–0.9` | The scariest sentence of the part. |
| Music drops out | shot `"silence": true` | Right *before* a scare. Silence is scarier than music. |
| Tension curve | shot `"tension": 0–1` | Drives the score: drone → dissonance → pulse speeds up → shimmer. Build steadily, peak at the reveal. |
| Scare hit | `"sfx": ["stinger"]` + `"flash": true` + `"camera": "crash_zoom"` + `"fx": ["shake"]` | The reveal. Max 2 per part. |
| Reveal swap | shot `"variants": [{"scene": "shots/04b.py", "at": 2.4}]` | Same framing, something appears or vanishes mid-shot. |
| Animation | shot `"anim": {"frames": 8, "fps": 4, "at": 0.5}` | A door creeping open, a figure stepping closer, a light dying (the shot script reads `T` 0→1). |
| Ambience | `"amb"` per shot: room, night, wind, rain, hum | Place sound: crickets outside, fridge hum in the hall. |
| SFX | buzz, tap, knock, creak, footsteps, breath, heartbeat, static, glitch, whoosh, rise, pop, tick | Time with `{"name": "tap", "at": 0.2}`. |

## Structure of a part (Part 1 template: see assets/examples/sleepover-p1)
1. **Cold open** (the scariest image, no context, 0.9 s).
2. **Hook line in the middle of the danger** + the counter (11:59 PM). Title card appears over shot 2 (`title_shot: 1`).
3. **The impossible fact** (the curiosity gap). Tension 0.5.
4. **Doubling down**: the detail becomes impossible ("But Theo is asleep… right next to me."). Tension 0.6.
5. **Temptation**: "I know I shouldn't. But I…" with silence and a beat. Tension 0.65.
6. **Reveal**: scare hit. Tension 0.85.
7. **Retreat / options**: where could I go? (show both choices on screen: the hallway, the friend). Tension 0.7.
8. **Second escalation**: closer, worse (tapping on the glass). Silence → hit. Tension 1.0.
9. **Twist line**: a final unsettling line from another character ("Noah… don't let him in.").
10. **Choice card**: both options must feel dangerous.

Later parts: open with `"recap": "YOU CHOSE: WAKE THEO"`, pay off that choice in the first 10 s, then run steps 3–10 again with
new information. Every part reveals *one* new fact about the mystery and raises *one* new question.

## Line-writing rules
- Short sentences. One idea per line. Max ~12 words per line.
- Concrete sensory details: "his phone is still glowing in his hand", not "something felt off".
- End lines on the scary word: "…Right at me." "…behind the curtain."
- No gore, no real people or brands. Suspense over shock.
