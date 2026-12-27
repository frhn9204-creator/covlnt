---
name: "auto-model-router"
description: "One-shot smart model routing: live-test every configured model, then make the best healthy one the default and rank the rest as the fallback ladder. Run when the user says 'auto route', 'find the best model', 'switch to auto', or when chats keep failing on the current model."
---

# Auto Model Router

Runs a real health-check against every model in the OpenClaw config (one tiny
5-token request each, in parallel), ranks survivors by quality tier then
latency, and hot-patches the default chain: best healthy model becomes
primary, the rest become ordered fallbacks. Quota cost: ~10 tokens per model.

## Steps

1. Run the router (60-90 seconds, parallel):
   - `py "D:\open claw\auto-route\auto_route.py"`
   - Progress + full ranking stream to `D:\open claw\auto-route\auto_route_result.txt` —
     read that file after completion and show the user the ranking table.
2. Report: the new primary, the fallback order, and which models failed the
   health check (with their HTTP codes — 429 = quota/rate, 401 = key, 404 =
   dead model id).
3. Remind the user: the model picker must stay on **Default** for the chain to
   apply; picking a specific model pins that chat (strict, no fallback).
4. If the user only wants a report without changing anything:
   `py "D:\open claw\auto-route\auto_route.py" --check`

## When to run

- User asks for "auto" / "best model" / routing
- After wiring a new provider key
- When many chats fail in a row (provider outage or quota death)
- NOT automatically — it burns ~10 tokens per model per run; only on demand.

## Pitfalls

- The script hot-patches config via `openclaw config patch` (journal-safe).
  Never edit openclaw.json directly.
- xKiro requests need the browser User-Agent (the script sends it).
- A model missing from the TIERS table scores 0 and never becomes primary —
  add new models to the table in the script when providers change.
