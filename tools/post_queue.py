#!/usr/bin/env python3
"""
Posting queue (media/queue.json). The poster (Claude scheduled task + Windsor, or you by hand) reads it.

  python3 tools/post_queue.py add <slug> <part> <mp4> <episode.json>   # used by the render workflow
  python3 tools/post_queue.py next                                       # print the next ready item (oldest first, alternating series)
  python3 tools/post_queue.py posted <slug> <part> <media_id>            # mark posted
  python3 tools/post_queue.py list
"""
import json, os, subprocess, sys, time

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
Q = os.path.join(ROOT, "media", "queue.json")

def load(): return json.load(open(Q)) if os.path.exists(Q) else []
def save(q): os.makedirs(os.path.dirname(Q), exist_ok=True); json.dump(q, open(Q, "w"), indent=2, ensure_ascii=False)

def pages_url(path):
    try:
        remote = subprocess.run(["git", "config", "--get", "remote.origin.url"], capture_output=True, text=True, cwd=ROOT).stdout.strip()
        slug = remote.split("github.com")[-1].lstrip(":/").removesuffix(".git"); owner, name = slug.split("/")[:2]
        return f"https://{owner.lower()}.github.io/{name}/{path}"
    except Exception:
        return path

def main():
    cmd = sys.argv[1]; q = load()
    if cmd == "add":
        slug, part, mp4, epf = sys.argv[2], int(sys.argv[3]), sys.argv[4], sys.argv[5]
        ep = json.load(open(epf))
        q = [x for x in q if not (x["slug"] == slug and x["part"] == part)]
        q.append({"slug": slug, "part": part, "series": ep["series"], "url": pages_url(mp4), "path": mp4,
                  "caption": ep.get("caption", ""), "choice": ep.get("choice"), "status": "ready", "rendered": int(time.time())})
        save(q); print("queued", slug, part)
    elif cmd == "next":
        ready = [x for x in q if x["status"] == "ready"]
        posted = [x for x in q if x["status"] == "posted"]
        last_slug = max(posted, key=lambda x: x.get("posted", 0))["slug"] if posted else None
        # never post part N+1 before part N; prefer a different series than the last post
        def ok(x): return all(y["status"] == "posted" for y in q if y["slug"] == x["slug"] and y["part"] < x["part"])
        ready = [x for x in ready if ok(x)]
        ready.sort(key=lambda x: (x["slug"] == last_slug, x["rendered"]))
        print(json.dumps(ready[0] if ready else None, ensure_ascii=False, indent=2))
    elif cmd == "posted":
        slug, part, mid = sys.argv[2], int(sys.argv[3]), sys.argv[4]
        for x in q:
            if x["slug"] == slug and x["part"] == part: x.update(status="posted", media_id=mid, posted=int(time.time()))
        save(q); print("ok")
    elif cmd == "list":
        for x in q: print(x["status"], x["slug"], x["part"], x["url"])

if __name__ == "__main__":
    main()
