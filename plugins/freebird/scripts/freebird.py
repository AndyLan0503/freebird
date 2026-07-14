"""Launch a contained, unattended agent run (freebird).

Harness-pluggable (--harness claude|codex):

- claude: headless Claude Code with a generated containment settings
  profile - prompts bypassed, containment via the profile's deny rules
  and the co-located freebird_guard.py PreToolUse hook. Resumes the same
  session after a usage-limit pause.
- codex: `codex exec` inside its OS sandbox (workspace-write: edits
  confined to the workspace, network disabled by default - keep it that
  way). Resumes with a fresh exec that continues from the durable
  artifacts (HANDOFF.md + freebird/ branch checkpoints), which is all the
  state the run keeps anyway.

The settings profile ships as a template whose PreToolUse hook command is
the literal placeholder __FREEBIRD_GUARD__. Installed plugins live in an
unpredictable cache dir, so at launch we resolve the guard absolutely
(co-located next to this file), substitute it into the template, and write
a temp settings file for `claude -p --settings`.

Usage: python3 freebird.py "the feature request" [--harness codex]
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

GUARD = Path(__file__).resolve().parent / "freebird_guard.py"
DEFAULT_TEMPLATE = Path(__file__).resolve().parent.parent / "profiles" / "freebird-settings.json"
GUARD_PLACEHOLDER = "__FREEBIRD_GUARD__"

USAGE_LIMIT = re.compile(r"usage limit reached\|(\d+)", re.IGNORECASE)
RATE_LIMIT_TEXT = re.compile(r"rate limit|usage limit", re.IGNORECASE)

START_PROMPT = "Follow the freebird unattended-run skill for this request: {request}"
CONTINUE_PROMPT = (
    "Continue the unattended run per the freebird unattended-run skill for this "
    "request: {request}. A previous session already started it - read "
    "HANDOFF.md and the latest freebird/ branch checkpoints first, then continue "
    "from where it left off."
)


def parse_reset_epoch(text: str) -> int | None:
    match = USAGE_LIMIT.search(text)
    return int(match.group(1)) if match else None


def looks_rate_limited(text: str) -> bool:
    return bool(RATE_LIMIT_TEXT.search(text))


def render_settings(template_path: Path, guard_path: Path) -> str:
    """Substitute the guard placeholder with a json-escaped absolute path.

    json.dumps gives us a quoted, escaped string; strip the surrounding
    quotes so the result drops cleanly into the template's own quotes.
    """
    template = template_path.read_text()
    guard_cmd = f'python3 {json.dumps(str(guard_path))}'
    escaped = json.dumps(guard_cmd)[1:-1]
    return template.replace(GUARD_PLACEHOLDER, escaped)


def build_command(request: str, resume: bool, settings: str,
                  harness: str = "claude") -> list[str]:
    if harness == "codex":
        prompt = (CONTINUE_PROMPT if resume else START_PROMPT).format(request=request)
        return ["codex", "exec", "--sandbox", "workspace-write", prompt]
    if resume:
        prompt = "Continue the unattended run per the freebird unattended-run skill."
        return ["claude", "-c", "-p", prompt, "--settings", settings]
    return ["claude", "-p", START_PROMPT.format(request=request),
            "--settings", settings]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", help="the feature request to run unattended")
    parser.add_argument("--harness", choices=["claude", "codex"], default="claude")
    parser.add_argument("--settings", default=None,
                        help="containment profile to use verbatim (claude harness "
                             "only); default generates one from the template")
    parser.add_argument("--print-settings", action="store_true",
                        help="print the generated settings JSON and exit")
    parser.add_argument("--max-waits", type=int, default=8,
                        help="how many usage-limit windows to wait through")
    parser.add_argument("--wait-seconds", type=int, default=900,
                        help="fallback wait when the limit message has no reset time")
    args = parser.parse_args(argv)

    if args.print_settings:
        sys.stdout.write(render_settings(DEFAULT_TEMPLATE, GUARD))
        sys.stdout.write("\n")
        return 0

    tmp_settings = None
    if args.harness == "claude":
        if args.settings is not None:
            settings_path = args.settings
            if not Path(settings_path).exists():
                print(f"settings profile not found: {settings_path}", file=sys.stderr)
                return 1
        else:
            rendered = render_settings(DEFAULT_TEMPLATE, GUARD)
            tmp = tempfile.NamedTemporaryFile(
                mode="w", suffix=".json", prefix="freebird-settings-", delete=False)
            tmp.write(rendered)
            tmp.close()
            tmp_settings = settings_path = tmp.name
    else:
        settings_path = args.settings or ""

    resume, waits = False, 0
    while True:
        proc = subprocess.run(
            build_command(args.request, resume=resume, settings=settings_path,
                          harness=args.harness),
            capture_output=True, text=True,
        )
        sys.stdout.write(proc.stdout)
        sys.stderr.write(proc.stderr)

        out = proc.stdout + proc.stderr
        epoch = parse_reset_epoch(out)
        if epoch is not None:
            delay = max(60, epoch - int(time.time()) + 60)
        elif proc.returncode != 0 and looks_rate_limited(out):
            delay = args.wait_seconds
        else:
            return proc.returncode

        if waits >= args.max_waits:
            print("freebird: max usage-limit waits reached; stopping", file=sys.stderr)
            return 1
        print(f"freebird: usage limit hit; sleeping {delay}s", file=sys.stderr)
        time.sleep(delay)
        resume, waits = True, waits + 1


if __name__ == "__main__":
    sys.exit(main())
