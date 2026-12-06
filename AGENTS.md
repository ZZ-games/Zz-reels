# ZZ Reels: AI story-reel factory (instructions for the coding agent)

This repo makes **"choose your path" animated POV horror/thriller Reels** for Instagram (@zz_productions1),
in the style of @trz_ftb and @horrorstar.99: low-poly toon 3D, a first-person fisheye camera with your own arms
holding a phone, narrated by the protagonist (Noah), ending on an A/B choice that viewers vote on in the comments.
Everything is free: Blender (bpy) renders the 3D, Kokoro speaks the voices, and the music and SFX are synthesized.

**Your job as the agent is to WRITE episodes: the story, episode.json, and the 3D shot scripts.**
Rendering happens automatically in GitHub Actions when you push (`.github/workflows/render.yml`), and posting is done
separately. So never spend session time on full renders.

## Read first (in this order)
1. `docs/suspense.md`: retention rules, hook bank, pacing tools. **Mandatory.**
2. `docs/art-style.md`: the visual style and the toon3d kit API.
3. `docs/episode-schema.md`: every episode.json field.
4. `series/the-sleepover/p1/`: the gold-standard example. Copy its patterns.
5. `docs/genres.md` (when starting a new series) and `docs/format-playbook.md` (background).

## Layout
- `kit/`: render.py (video), toon3d.py (3D kit), tally.py (votes), setup.sh (one-time install).
- `tools/new_part.py`: scaffolds the next part (copies chars.py, cast, palette, recap from votes).
- `tools/validate.py`: the quality gate. **An episode must pass before you commit it.**
- `tools/post_queue.py`: the posting queue (media/queue.json).
- `series/<slug>/series.json`: title, genre, outline, status. `series/<slug>/votes.json`: vote results (written by the poster).
- `series/<slug>/p<N>/`: `episode.json` + `shots/chars.py` + `shots/NN.py`.
- `media/<slug>/part<N>.mp4`: rendered by CI (served on GitHub Pages for Instagram).

## Workflow for ONE part (about 15–20 min of agent time)
```bash
python3 tools/new_part.py <slug>                 # continue a series (reads votes.json) → prints the folder
python3 tools/new_part.py --new "Title" --genre horror   # or start a new series (then write series.json outline + chars.py)
```
1. Read `_notes` in the new episode.json (previous choice, winner, last clock time). Pay off the winning choice
   in the first 10 s, then delete `_notes`.
2. Write 10–12 shots following docs/suspense.md (hook in the first second, never self-introduce, a curiosity gap,
   the hud clock, silence before each scare, max 2 stingers, a twist before the choice, risk notes on both options).
3. Write each `shots/NN.py` with the toon3d kit (reuse and adapt shots from earlier parts; keep `chars.py` identical
   across a series). Reuse a scene file in several shots where it fits (same room, different moment), as the example does.
4. Check it:
   ```bash
   python3 tools/validate.py series/<slug>/p<N>            # must print OK
   python3 tools/validate.py series/<slug>/p<N> --draft    # if bpy is installed: test-renders every shot tiny
   ```
5. Commit and push. CI renders it (~10 min) and adds it to media/queue.json.

If you can install packages, `bash kit/setup.sh` once lets you use `--draft`, or
`python3 kit/render.py series/<slug>/p<N>/episode.json --preview` for a quick video check. That's optional; CI does the real render.

## Batch mode (what to do when the user says "run the batch")
Work through this list until the session ends; **commit and push after every finished part** so nothing is lost:
1. For every series in `series/*/series.json` with status "active" whose latest part has a vote result in votes.json
   and no next part yet → write the next part.
2. If fewer than 3 series are active → start a new series (follow the genre rotation in docs/genres.md:
   every second series is horror). Write its outline (6–10 parts) in series.json, its chars.py, and Part 1.
3. When the queue has fewer than 4 unposted videos → write a standalone Part 1 of a new series as a backup.
4. A series that has reached its planned final part → write the finale (`hook_text: "PART N - FINAL"`,
   no choice, resolve the mystery, "Follow for the next story.") and set status "finished".

## Hard rules
- Never introduce the narrator by name in the opening. Never copy other creators' stories, characters, names or art.
- No gore, no real people or brands, and "⚠️fiction" in horror captions.
- Keep voices fixed per character: Noah = Kokoro `am_puck`, speed 1.1.
- Don't edit `kit/` unless asked. If a kit function is missing, build the shape from primitives in the shot script.
- Small commits with clear messages: `the-sleepover: part 2`.
