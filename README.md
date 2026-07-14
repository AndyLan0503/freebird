# freebird

One command to let an AI agent run unattended on a task while you are away -
safely. Point it at a request, walk off, and come back to a local branch of
checkpoint commits and a `HANDOFF.md` you review before anything leaves your
machine. A free bird, but it comes home.

## The safety model

An unattended agent with permission prompts bypassed is only as safe as what
still constrains it when nobody is watching. freebird's constraint is a
`PreToolUse` guard that runs on **every** tool call, regardless of permission
mode - so it holds even with prompts off:

- **Edits are confined to the repository.** Any Write/Edit/NotebookEdit whose
  resolved path escapes the repo root is blocked.
- **No network, no remote, no secrets.** Web tools, cloud/infra CLIs, and
  network commands (`curl`, `wget`, `ssh`, ...) are blocked; remote git
  (`push`/`pull`/`fetch`/`remote`) and registry/package publishing are
  blocked; secret-file reads (`.env`, `*.pem`, service-account JSON) are
  denied. Local-only subcommands of blocked tool families (`terraform fmt`,
  `helm lint`) are allowed, but only when they match the whole command - no
  chaining or substitution rides through.
- **Local commits only; push/merge/deploy stay human.** The agent checkpoints
  onto a `freebird/<slug>` branch. You review that branch and push it
  yourself. freebird never pushes.

This is defense, not proof. For hostile inputs, run the whole session inside a
**network-isolated container** as the outer wall - the guard is the inner one.

## Harness support

- **claude** - headless Claude Code (`claude -p`) with a generated containment
  settings profile whose deny-list and `PreToolUse` guard hook enforce the
  model above.
- **codex** - `codex exec` inside its OS sandbox (`workspace-write`, network
  disabled), resuming from the same durable artifacts.

## Install

Requires `python3` on your PATH (stdlib only — no packages to install).

```
/plugin marketplace add AndyLan0503/freebird
/plugin install freebird@freebird
```

## Usage

```
/freebird "your task"
```

From a normal (prompted) session, `/freebird` launches the contained run. When
it finishes, checkpoints are on a `freebird/<slug>` branch and the plan of
record is in `HANDOFF.md`. Review, then push it yourself.

## How it works

1. The launcher (`scripts/freebird.py`) resolves the co-located guard by
   absolute path, reads the profile template (`profiles/freebird-settings.json`),
   substitutes the guard path into the template's `PreToolUse` hook, and writes
   a temporary settings file. Absolute resolution matters: an installed plugin
   lives in an unpredictable cache directory.
2. It spawns `claude -p --settings <temp>` (or `codex exec`) on the
   unattended-run skill for your request.
3. When the run hits a usage limit, the launcher waits out the window and
   resumes the same session, picking up from the last checkpoint.

## License

MIT. See [LICENSE](LICENSE).
