---
name: computer
description: Covlnt's own isolated cloud computer (node 7ca50f). Use it for code
  execution, experiments, project builds, and anything risky or sandbox-worthy.
  Linux, disposable, separate from the laptop.
---

# Covlnt's Computer (node 7ca50f)

You have your OWN computer: a paired Linux node named **7ca50f**.
It is a cloud sandbox, isolated from the user's laptop. You are free to
experiment on it - that is what it is for.

## How to use it

Run commands with your normal **exec** tool with `host: "node"` and
`node: "7ca50f"` (two separate parameters - host selects the kind, node
selects which machine):

- exec { command: "hostname", host: "node", node: "7ca50f" }
- exec { command: "python3 script.py", host: "node", node: "7ca50f" }

IMPORTANT: host must be the literal string "node" - never put 7ca50f in host.

NEVER use host when the task belongs on the laptop (user files, Obsidian,
desktop control, exports to D:\Covlnt Exports). USE host=7ca50f for:
- running/exercising code, tests, builds
- cloning repos, installing packages, experiments
- long or risky shell work the user sandboxed on purpose
- anything the user calls "in your computer", "on the box", "sandboxed"

## Machine facts

- Linux (gVisor sandbox), hostname 7ca50f
- 256 MB RAM (light tasks only; no heavy builds), ~234 GB disk
- node 24: /opt/computer/node24/bin/node ; python3.12 preinstalled
- your workspace there: /opt/computer/workspace (create it when needed)
- internet: yes (curl/pip/npm work)

## Rules

- The box has 256 MB RAM: do not run heavy compilers or big dev servers on it.
- Files you create there stay there; tell the user the path when something
  is worth keeping.
- If the node is unreachable, say so plainly and fall back to asking the user.
