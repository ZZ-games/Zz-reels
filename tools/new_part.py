#!/usr/bin/env python3
"""
Scaffold the next part so the agent only has to write story + shots.

Continue a series (copies chars.py, cast, palette, voices; fills recap from votes.json):
    python3 tools/new_part.py the-sleepover

Start a new series:
    python3 tools/new_part.py --new "The Night Bus" --genre horror --lead noah

Prints the folder to edit. Then: write episode.json shots + lines, write shots/NN.py, run tools/validate.py.
"""
import argparse, json, os, re, shutil, glob

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SER = os.path.join(ROOT, "series")

PALETTES = {  # accent, option_b, music key
    "horror": ("#e3262e", "#1d6fe0", "D"), "survival": ("#f77f00", "#2a9d8f", "D"), "mystery": ("#e9c46a", "#6d597a", "E"),
    "scifi": ("#00b4d8", "#ff006e", "C"), "zombie": ("#80b918", "#d00000", "G"), "prison": ("#e85d04", "#3a86ff", "D"),
    "heist": ("#ffd60a", "#7209b7", "F"), "fantasy": ("#9d4edd", "#06d6a0", "E"), "disaster": ("#ff5400", "#00bbf9", "A"),
    "school": ("#ff4d6d", "#4361ee", "C"), "comedy": ("#fb5607", "#3a86ff", "G"),
}
LEADS = {"noah": {"engine": "kokoro", "voice": "am_puck*0.6+am_michael*0.4", "speed": 0.92}}

def slugify(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slug", nargs="?"); ap.add_argument("--new"); ap.add_argument("--genre", default="horror")
    ap.add_argument("--lead", default="noah")
    a = ap.parse_args()
    if a.new:
        slug = slugify(a.new); d = os.path.join(SER, slug, "p1")
        if os.path.exists(d): raise SystemExit(f"{d} exists")
        os.makedirs(os.path.join(d, "shots"))
        acc, ob, key = PALETTES.get(a.genre, PALETTES["horror"])
        shutil.copy(os.path.join(ROOT, "series", "the-sleepover", "p1", "shots", "chars.py"), os.path.join(d, "shots", "chars.py"))
        ep = skeleton(a.new, 1, a.genre, a.lead, {a.lead: LEADS.get(a.lead, LEADS["noah"])}, acc, ob, key, None)
        json.dump(ep, open(os.path.join(d, "episode.json"), "w"), indent=2, ensure_ascii=False)
        open(os.path.join(SER, slug, "series.json"), "w").write(json.dumps(
            {"title": a.new, "genre": a.genre, "lead": a.lead, "status": "active", "parts_planned": 8, "outline": "WRITE A 6–10 PART OUTLINE HERE"}, indent=2))
        print(d); print("NOTE: rewrite shots/chars.py for this series (characters, sets). See docs/art-style.md."); return
    parts = sorted(glob.glob(os.path.join(SER, a.slug, "p*")), key=lambda p: int(re.sub(r"\D", "", os.path.basename(p)) or 0))
    if not parts: raise SystemExit("no parts yet; use --new")
    last = parts[-1]; prev = json.load(open(os.path.join(last, "episode.json"))); n = prev["part"] + 1
    d = os.path.join(SER, a.slug, f"p{n}"); os.makedirs(os.path.join(d, "shots"), exist_ok=False)
    shutil.copy(os.path.join(last, "shots", "chars.py"), os.path.join(d, "shots", "chars.py"))
    votes = {}
    vp = os.path.join(SER, a.slug, "votes.json")
    if os.path.exists(vp): votes = json.load(open(vp)).get(str(prev["part"]), {})
    ch = prev.get("choice", {})
    if votes.get("winner") in ("A", "B"):
        win = ch.get("a" if votes["winner"] == "A" else "b", "?"); pct = votes.get("pct")
        recap = f"{pct}% SAID: {win.upper()}" if pct else f"YOU CHOSE: {win.upper()}"
    else:
        win = None; recap = "LAST TIME…"
    pal = prev.get("palette", {})
    ep = skeleton(prev["series"], n, prev.get("genre", "horror"), prev.get("narrator"), prev.get("cast"),
                  pal.get("accent", "#e3262e"), pal.get("option_b", "#1d6fe0"), prev.get("music", {}).get("key", "D"), recap)
    last_hud = next((s.get("hud") for s in reversed(prev["shots"]) if s.get("hud")), None)
    ep["_notes"] = {"previous_choice": ch, "winner": win, "votes": votes, "last_hud": last_hud,
                    "todo": "Pay off the winning choice in the first 10 s. Advance the hud clock a few minutes. Delete _notes when done."}
    json.dump(ep, open(os.path.join(d, "episode.json"), "w"), indent=2, ensure_ascii=False)
    print(d)

def skeleton(series, n, genre, lead, cast, acc, ob, key, recap):
    ep = {"series": series, "part": n, "genre": genre, "hook_text": f"PART {n}", "narrator": lead, "cast": cast,
          "palette": {"accent": acc, "highlight": "#ffd400", "dialogue": "#8fe6ff", "emphasis": "#ff4a3d",
                      "option_a": acc, "option_b": ob, "vignette": 0.7, "grain": 6},
          "music": {"key": key}, "amb": "room", "cold_open": {"shot": 7, "seconds": 0.9}, "title_shot": 1,
          "shots": [{"scene": "shots/01.py", "camera": "push_in", "tension": 0.45, "hud": "11:59 PM",
                     "lines": [{"say": "WRITE THE HOOK LINE (mid-danger, a question the viewer needs answered)"}]}],
          "choice": {"question": "?", "say": "Do I ... or ...? Comment A or B. Part %d tomorrow." % (n + 1),
                     "a": "", "a_note": "", "b": "", "b_note": "", "seconds": 5},
          "caption": f"{series}. Part {n}. <cliffhanger> <A> or <B>? Comment A or B 👇 Part {n + 1} tomorrow. ⚠️fiction #pov #story #{genre} #animation #whatwouldyoudo"}
    if recap: ep["recap"] = recap
    return ep

if __name__ == "__main__":
    main()
