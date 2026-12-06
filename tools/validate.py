#!/usr/bin/env python3
"""
Quality gate for an episode. Run before every commit:

    python3 tools/validate.py series/<slug>/p<N>            # rules + file checks
    python3 tools/validate.py series/<slug>/p<N> --draft    # also test-renders every shot tiny (needs bpy)

Exit code 1 = must fix. Warnings are advice. Rules come from docs/suspense.md (retention research).
"""
import json, os, re, subprocess, sys

def main():
    d = sys.argv[1].rstrip("/"); draft = "--draft" in sys.argv
    ep_path = os.path.join(d, "episode.json")
    errs, warns = [], []
    try:
        ep = json.load(open(ep_path))
    except Exception as e:
        print(f"ERROR episode.json does not parse: {e}"); sys.exit(1)
    E = errs.append; Wn = warns.append
    shots = ep.get("shots", [])
    part = ep.get("part", 1)
    narr = ep.get("narrator")
    cast = ep.get("cast", {})
    for k in ("series", "part", "narrator", "cast", "shots", "caption"):
        if k not in ep: E(f"missing key '{k}'")
    if narr and narr not in cast: E(f"narrator '{narr}' not in cast")
    finale = "FINAL" in ep.get("hook_text", "").upper()
    if not finale:
        ch = ep.get("choice")
        if not ch: E("no 'choice' (only the finale may skip it; set hook_text 'PART N - FINAL')")
        else:
            for k in ("question", "a", "b", "a_note", "b_note", "say"):
                if not ch.get(k): E(f"choice.{k} missing (risk notes a_note/b_note are required)")
            if "comment a or b" not in ch.get("say", "").lower(): E("choice.say must end with 'Comment A or B…'")
    if not (9 <= len(shots) <= 12): Wn(f"{len(shots)} shots: aim for 9–11")
    if not ep.get("cold_open"): E("no cold_open: open on the scariest image (docs/suspense.md)")
    if part > 1 and not ep.get("recap"): E("Part 2+ needs 'recap' like '68% SAID: WAKE THEO'")
    if not shots: E("no shots"); report(errs, warns)
    if not shots[0].get("hud") and not ep.get("hud"): E("first shot needs a 'hud' clock/counter, e.g. '11:59 PM'")
    # lines
    words = 0; first_lines = []
    for i, sh in enumerate(shots):
        if not sh.get("black") and not (sh.get("scene") or sh.get("png") or sh.get("svg")):
            E(f"shot {i}: no scene/png/svg and not black")
        if sh.get("scene") and not os.path.exists(os.path.join(d, sh["scene"])):
            E(f"shot {i}: missing file {sh['scene']}")
        for v in sh.get("variants", []):
            if v.get("scene") and not os.path.exists(os.path.join(d, v["scene"])): E(f"shot {i}: missing variant {v['scene']}")
        for ln in sh.get("lines", []):
            say = ln if isinstance(ln, str) else ln.get("say", "")
            who = narr if isinstance(ln, str) else ln.get("who", narr)
            if who not in cast: E(f"shot {i}: speaker '{who}' not in cast")
            n = len(say.replace("*", "").split()); words += n
            if n > 14: Wn(f"shot {i}: line has {n} words (max ~12): '{say[:40]}…'")
            if i < 3: first_lines.append(say.lower())
    if not shots[0].get("lines"): E("first shot must have a spoken line (speech within the first 1.5 s)")
    intro = re.compile(r"\b(my name('?s| is)|i'?m noah|i am noah|hi,? i'?m|hey,? i'?m)\b")
    for l in first_lines:
        if intro.search(l): E(f"self-introduction in the opening ('{l[:40]}'): never introduce the narrator; let another character say his name later")
    if words < 110: Wn(f"only {words} spoken words (~{words / 2.6:.0f}s): aim for 130–190 for 55–75 s")
    if words > 210: Wn(f"{words} spoken words: likely over 80 s, trim")
    stingers = [i for i, sh in enumerate(shots) if any((x if isinstance(x, str) else x.get("name")) in ("stinger", "hit") for x in sh.get("sfx", []))]
    if len(stingers) > 2: E(f"{len(stingers)} scare hits (stinger) — max 2 per part")
    if not stingers and not finale: Wn("no scare hit at all")
    for i in stingers:
        if i > 0 and not (shots[i - 1].get("silence") or shots[i - 1].get("black") or shots[i].get("beat", 0) >= 0.5):
            Wn(f"shot {i}: scare without silence before it (set the previous shot 'silence': true)")
    tens = [sh.get("tension", 0) for sh in shots]
    if tens and max(tens) < 0.9: Wn("tension never reaches 0.9: build to a real peak")
    cap = ep.get("caption", "")
    if f"part {part}" not in cap.lower(): E("caption must contain 'Part N'")
    if not finale and "comment a or b" not in cap.lower(): E("caption must contain 'Comment A or B'")
    if "fiction" not in cap.lower() and ep.get("genre") == "horror": Wn("add ⚠️fiction to horror captions")
    if not os.path.exists(os.path.join(d, "shots", "chars.py")): E("shots/chars.py missing (series characters + sets)")
    if draft:
        kit = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kit")
        env = dict(os.environ, PYTHONPATH=os.path.abspath(kit))
        files = sorted({sh["scene"] for sh in shots if sh.get("scene")} | {v["scene"] for sh in shots for v in sh.get("variants", []) if v.get("scene")})
        for f in files:
            out = f"/tmp/draft_{os.path.basename(f)}.png"
            r = subprocess.run([sys.executable, os.path.basename(f), "--out", out, "--w", "180", "--h", "320", "--samples", "4"],
                               cwd=os.path.join(d, os.path.dirname(f)), env=env, capture_output=True, text=True)
            if not os.path.exists(out): E(f"{f} failed to render:\n{(r.stderr or r.stdout)[-800:]}")
            else: os.remove(out)
    report(errs, warns, words)

def report(errs, warns, words=0):
    for w in warns: print("WARN ", w)
    for e in errs: print("ERROR", e)
    print(f"{'FAIL' if errs else 'OK'}  ({len(errs)} errors, {len(warns)} warnings, {words} words)")
    sys.exit(1 if errs else 0)

if __name__ == "__main__":
    main()
