---
description: Run a task unattended in a contained, prompt-bypassed session. From a normal session, launches the contained run.
allowed-tools: Bash
---

Request:

$ARGUMENTS

Two cases, by how this session was started:

- **This session is already contained** (launched by `freebird.py` or
  `claude --settings <freebird settings>` - permission prompts are
  bypassed): follow the freebird `unattended-run` skill for the request
  directly.
- **This is a normal session** (prompts active): do NOT run the skill
  here. Launch the contained run instead:

      python3 "${CLAUDE_PLUGIN_ROOT}/scripts/freebird.py" "<request>"

  Then report that it is running, where its checkpoints land (a
  `freebird/<slug>` branch and `HANDOFF.md` at the repo root), and that
  the human reviews the branch and pushes it - freebird never pushes.
