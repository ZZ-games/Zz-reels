# Art style: low-poly toon 3D, first-person fisheye

## What the reference videos look like
From the opening frames of 20 Reels (14 from @trz_ftb, 8 from @horrorstar.99), Dec 2026:
- **Low-poly 3D, flat cel-shaded colors, thin black outlines** on silhouettes and edges.
- **Chunky, toy-like people**: cylinder arms and legs, round heads, **big googly eyes** (often round glasses), simple mouths. Bold solid clothing colors (orange hoodie, blue jumpsuit, red jersey).
- **First-person fisheye camera**: your own arms come up from the bottom of the frame. You usually hold a phone
  whose screen shows the **time**, and the time moves forward across parts (19:45 → 20:00 → 20:11 → 20:14).
  The protagonist's sleeves are always the same color, so viewers recognize "you".
- Settings are ordinary places made eerie: houses at night, birthday parties, airplane aisles, school gyms, prison cells,
  snowy parks, supermarkets, buses. Warm lamp-lit interiors; blue moonlit exteriors with visible yellow street-lamp light cones.
- **Title card** on Part openings (horrorstar.99): huge "THE" in white over the main word in red, plus a red rounded "PART 3" or "PART 4 - FINAL" pill.
- **Captions**: sentence case, bold condensed font, white with a black outline, the spoken word highlighted yellow, mid-frame.
- Some text lives in the scene itself (signs, a clock on the wall showing the time, "SLEEP" on a cup, "VOTE" posters).

The skill copies this *style*, never their characters, stories or scenes.

## How we make it: `scripts/toon3d.py` (Blender, free)
Each shot is a short Python file in `shots/NN.py`. render.py runs it with Blender's `bpy` module (Cycles on CPU,
Toon BSDF, Freestyle outlines). A wide 11 mm lens plus barrel distortion in post gives the fisheye look.
About 30–60 s per shot at final quality. Draft one shot at a time with:
`python3 shots/03.py --out /tmp/s3.png --w 360 --h 640 --samples 10` (~10 s), then look at it.

Put each series' characters and recurring sets in `shots/chars.py` and import it from every shot
(see `assets/examples/sleepover-p1/shots/chars.py`). Copy chars.py forward to every new part so characters stay identical.

### Kit reference
Setup: `reset(sky, ambient)` must be called first. Units are meters, +Z is up, and the default POV looks along +Y.
- **Camera**: `cam_pov(eye=(x,y,1.6), look=(x,y,z), fisheye=True)` for POV; `cam(eye, look, lens=22)` for normal close-ups.
- **You**: `pov_arms(sleeve, skin, holding=...)`, where holding is `phone` (with `phone_text="20:14"`), `flashlight`,
  `key`, `reach`, `both_up` or `none`. Call it after the camera.
- **People**: `person(loc, rot_z, shirt, pants, skin, hair, hair_style, expression, pose, glasses, hat, number, height)`.
  - expression: neutral | smile | shock | scared | angry | asleep
  - pose: stand | sit | arms_up | point | wave | hands_on_head | hold_phone
  - hair_style: short | curly | buns | long | ponytail | bald
  - hat: party | cap
  - Lying down: rotate the returned group (see `theo(lying=True)` in the example).
  - Creepy figure: all-black colors, `eyes="dot"`, plus two small `ball(..., kind="emit", emit=6)` for glowing eyes.
- **Sets**: `room(w, d, h, wall, wall2, floor, ceiling, trim, ceiling_light, right_hole=(y,z,w,h))`, `door(open_deg)`,
  `window(see_through=True)`, `table`, `chair`, `bed`, `lamp(on)`, `house(lit)`, `tree(snow)`, `bush`, `fence`,
  `streetlight` (with a light cone), `ground`, `night_sky`, `clock_sign("20:00")`, `beam(top, r, h)`.
- **Primitives**: `box`, `cyl`, `ball`, `cone`, `plane`, `limb(p0, p1, r)`, `ring`, `text(s, loc, size)`, `empty`.
  `kind="emit"` makes something glow (screens, lamps, eyes).
- **Lights**: `point_light`, `sun`, `spot`. Keep powers modest; the materials already have a flat fill.

### Composition rules
- 6–8 shots per part. Mix: an establishing POV, a phone or close-up insert, a companion reaction, the threat or reveal, and a "where do I go" POV.
- **Keep the middle band (45–55% height) readable**: captions sit at 50%. Phones and hands sit lower, faces higher.
- Night interiors: darker walls and ceiling, one warm practical light (lamp or TV) and one cool light (window or moon).
- The threat is shown, never gory: silhouettes, glowing eyes, an open door, a hand on glass.
- After drafting every shot, make a contact sheet and **look at it**. Fix faces hidden by hair, objects clipping into
  each other, dark mush, or text too small to read on a phone.
- Original designs only: no known characters, brands, logos or real people.
