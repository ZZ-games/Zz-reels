#!/usr/bin/env python3
"""
Count A/B votes from Instagram comments.

Input: a JSON file holding a list of comment rows (the rows Windsor's get_data returns
for fields comment_text, comment_username, comment_like_count), or a plain list of strings.

    python3 tally.py comments.json --a "Step out" --b "Close doors"

Rules
- One vote per username (their latest clear vote wins). Rows without usernames count individually.
- A comment votes A if it is "A", starts with "A " / "A!" / "a)", or contains option A's key words
  and none of option B's (same for B). Comments mentioning both, or neither, don't count.
- A comment's likes add +1 per like (capped at 5): people like the comment they agree with.
Prints JSON: winner ("A", "B" or "tie"), counts, total, top_comment (best-liked voting comment).
"""
import argparse, json, re

STOP = {"the", "a", "an", "to", "of", "and", "or", "it", "you", "your", "go", "do", "him", "her", "them", "in", "on", "at"}

def keys(opt):
    return [w for w in re.findall(r"[a-z0-9']+", opt.lower()) if w not in STOP and len(w) > 2]

def vote(text, ka, kb):
    t = text.strip().lower()
    if re.fullmatch(r"[\s\W]*a[\s\W]*", t) or re.match(r"^(option\s*)?a[\s!.)\-:]", t + " "):
        return "A"
    if re.fullmatch(r"[\s\W]*b[\s\W]*", t) or re.match(r"^(option\s*)?b[\s!.)\-:]", t + " "):
        return "B"
    ha = any(re.search(rf"\b{re.escape(k)}", t) for k in ka)
    hb = any(re.search(rf"\b{re.escape(k)}", t) for k in kb)
    if ha and not hb: return "A"
    if hb and not ha: return "B"
    return None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("comments"); ap.add_argument("--a", required=True); ap.add_argument("--b", required=True)
    ap.add_argument("--own", default="", help="your own username, excluded")
    x = ap.parse_args()
    rows = json.load(open(x.comments))
    if isinstance(rows, dict):
        rows = rows.get("data", rows.get("rows", []))
    ka, kb = keys(x.a), keys(x.b)
    per_user, anon = {}, []
    for r in rows:
        if isinstance(r, str):
            r = {"comment_text": r}
        txt = r.get("comment_text") or r.get("text") or ""
        user = (r.get("comment_username") or r.get("username") or "").lower()
        if user and user == x.own.lower():
            continue
        if r.get("comment_parent_id"):
            continue  # replies are usually arguments, not votes
        v = vote(txt, ka, kb)
        if not v:
            continue
        item = (v, txt, int(r.get("comment_like_count") or 0), r.get("comment_timestamp", ""))
        if user:
            if user not in per_user or item[3] >= per_user[user][3]:
                per_user[user] = item
        else:
            anon.append(item)
    votes = list(per_user.values()) + anon
    c = {"A": 0, "B": 0}
    for v, _, likes, _ in votes:
        c[v] += 1 + min(likes, 5)
    winner = "tie" if c["A"] == c["B"] else ("A" if c["A"] > c["B"] else "B")
    top = max(votes, key=lambda z: z[2], default=None)
    print(json.dumps({"winner": winner, "counts": c, "voters": len(votes),
                      "top_comment": top[1] if top else None}, ensure_ascii=False))

if __name__ == "__main__":
    main()
