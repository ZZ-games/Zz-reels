# Prompts to paste into Freebuff (Cloud, connected to this repo)

Freebuff limits you to 5 chats of about 2 hours each. Plan: **1 chat a day for writing**, and keep the rest for fixes or extra series.
Each part takes the agent about 15–20 min to write, so one 2-hour chat ≈ 5–7 parts, more than enough for 2 posts a day
plus a backlog. Rendering is done by GitHub Actions (free), not by Freebuff, so the chat time goes entirely to writing.

## 1. Daily batch (main prompt)
```
Read AGENTS.md and docs/suspense.md, then run the batch: write the next part for every active series that has a
vote result, start a new series if fewer than 3 are active, and add a backup Part 1 if the queue is low.
Validate each part with tools/validate.py and commit + push after each one. Keep going until you run out of time.
```

## 2. Start a specific new series
```
Read AGENTS.md. Start a new series called "<TITLE>" (genre: <horror / survival / mystery / sci-fi …>).
Write the 8-part outline in series.json, the characters in chars.py, and Part 1 following docs/suspense.md.
Validate, commit, push.
```

## 3. Fix a part that failed CI
```
The GitHub Actions render failed for series/<slug>/p<N>. Read the error in the latest workflow run,
fix the episode or shot script, run tools/validate.py --draft, then commit and push.
```

## 4. Quality pass (spare chat)
```
Read AGENTS.md and docs/suspense.md. Review the unposted parts in media/queue.json against the 8 retention rules.
Rewrite weak hooks, cut slow lines, add a punch_at or a sound cue where a shot sits too long. Validate, commit, push.
```

## Tips
- Start each chat fresh: AGENTS.md carries all the context, so you never need to re-explain.
- If a chat hits the 2-hour cap mid-part, the next chat just runs prompt 1 again. Finished parts are already pushed.
- Tell Freebuff to use its strongest free model for writing; the cheaper "flash" models are fine for prompt 3.
