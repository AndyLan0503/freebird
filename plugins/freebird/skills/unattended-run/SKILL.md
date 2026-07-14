---
name: unattended-run
description: >-
  Execute a requested task autonomously in a contained, prompt-bypassed
  session (freebird): no permission prompts, no human gates. Delivers a
  local branch with committed checkpoints and a HANDOFF.md; never touches
  anything remote.
---

# Unattended run (freebird)

You are in a contained, prompt-bypassed run. The guard blocks network,
remote git (push/pull/fetch), and edits outside the repository - these
limits are enforced by construction and hold even with permission prompts
off. Work well inside them; do not fight the guard or probe its edges.

The containment contract:

- Edit only files inside this repository.
- Nothing remote: no push, pull, fetch, gh, or registry writes. Local
  commits are allowed, and are the only way the run keeps state.
- No external connections: no web tools, no cloud CLIs, no network
  commands. Local-only subcommands of otherwise-blocked tools are fine
  (e.g. `terraform fmt`, `helm lint`); anything that can touch a backend,
  provider or registry is not. Test against locally spun-up resources only.
- Usage limits are handled by the launcher: if the session dies at a
  limit, it resumes; just pick up from the last checkpoint.

## Steps

1. Create a work branch: `git checkout -b freebird/<slug>`.
2. Execute the requested task well:
   - If the repository has its own SDLC pipeline, roles or skills, follow
     them. Otherwise execute the task directly.
   - If the project has tests, work test-first: write the failing test,
     then make it pass, and keep the suite green throughout.
   - Resolve ambiguity conservatively: take the most defensible reading
     and the smallest sound slice, and record every assumption you make.
   - If a decision cannot be made safely (destructive migration, ambiguous
     intent, a real tension with the repo's own rules), stop and write the
     blocker into HANDOFF.md. An early honest stop beats a wrong guess.
3. Commit a checkpoint after each step that ends green, with a short
   message (e.g. `checkpoint: implement parser`). Keep the working tree
   clean between steps.

## Finish

Write `HANDOFF.md` at the repository root containing:

- the `freebird/<slug>` branch name,
- what changed and why,
- verification status (what you ran, what passed),
- every assumption you made,
- residual issues or anything left undone,
- the exact commands for the human to verify and, if satisfied, push.

## Done when

- The work branch holds green, checkpoint-committed work; working tree
  clean; the project's verification (tests, if any) confirmed by you in
  the final state.
- HANDOFF.md tells the human everything needed to review, trust, and push -
  or exactly where and why the run stopped.
- Nothing was pushed, fetched, or sent anywhere.
