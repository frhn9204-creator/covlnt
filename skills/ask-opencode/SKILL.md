---
name: "ask-opencode"
description: "Delegate a task to a FREE model through the official OpenCode CLI (DeepSeek V4.1-Flash, GLM-5.3-Flash, MiMo-V2.6-Flash). Use when the user names DeepSeek/opencode models, or asks for a free second opinion, or wants a coding question answered by a specific free model."
---

# Ask OpenCode (free DeepSeek / GLM-5.3-Flash / MiMo)

Runs the official OpenCode CLI headlessly — its free-tier models are ONLY
accessible through OpenCode itself, so this bridge shells out to it.

## Steps

1. Pick the model (user may name one; default `deepseek-v4.1-flash-free`):
   - `deepseek-v4.1-flash-free` — DeepSeek V4.1 Flash, free (default)
   - `glm-5.3-flash-free` — GLM 5.3 Flash, free
   - `mimo-v2.6-flash-free` — Xiaomi MiMo 2.6 Flash, free
2. Call it (short prompts as an argument; longer text via stdin):
   - `cmd /c ""D:\open claw\opencode-bridge\ask.bat" deepseek-v4.1-flash-free "QUESTION HERE""`
   - stdin form: `type prompt.txt | cmd /c ""D:\open claw\opencode-bridge\ask.bat" glm-5.3-flash-free"`
3. The reply appears on stdout after the `> build · <model>` line. Report it,
   noting which free model produced it.

## Constraints

- Prompt max ~8,000 characters as an argument — use -Stdin beyond that.
- Each call spins up the CLI: allow 10-60s. Not for chatty back-and-forth.
- This is DELEGATION (one-shot answers/code), not a conversation provider.
- Do NOT try to call opencode.ai's API directly — the free tier rejects
  non-OpenCode clients by design; the CLI is the only sanctioned door.
