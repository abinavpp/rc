#!/usr/bin/env python3
# Prints the model-scoped weekly limit, from the undocumented claude.ai usage
# endpoint behind /usage. With --all, prints every limit instead, one per
# line: kind, model ("all" when unscoped), percent used, reset time (UTC).
import json
import sys
import time
import urllib.request
from pathlib import Path

CACHE = Path.home() / ".claude/cache/scoped-quota-cache"
CREDS = Path.home() / ".claude/.credentials.json"
TTL = 300


def limits():
    """Returns the usage endpoint's list of limits."""
    tok = json.loads(CREDS.read_text())["claudeAiOauth"]["accessToken"]
    req = urllib.request.Request(
        "https://api.anthropic.com/api/oauth/usage",
        headers={
            "Authorization": f"Bearer {tok}",
            "anthropic-beta": "oauth-2025-04-20",
        },
    )
    return json.load(urllib.request.urlopen(req, timeout=5)).get("limits", [])


def print_all():
    """Prints every limit, uncached."""
    for lim in limits():
        model = ((lim.get("scope") or {}).get("model") or {}).get("display_name")
        print(lim.get("kind"), model or "all", lim.get("percent"),
              (lim.get("resets_at") or "")[:16])


def fetch():
    """Returns the statusline's line for the model-scoped weekly limit."""
    for lim in limits():
        model = ((lim.get("scope") or {}).get("model") or {}).get("display_name")
        if lim.get("kind") == "weekly_scoped" and model:
            return f"{lim['percent']} {model} {(lim.get('resets_at') or '')[:16]}"
    return None


def cached():
    try:
        return CACHE.read_text()
    except OSError:
        return ""


def main():
    """Prints the statusline's line, refreshed at most every TTL seconds."""
    if CACHE.exists() and time.time() - CACHE.stat().st_mtime < TTL:
        print(cached(), end="")
        return
    try:
        out = fetch()
    except Exception:
        out = None
    if not out:
        print(cached(), end="")
        return
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(out)
    print(out, end="")


if "--all" in sys.argv[1:]:
    print_all()
else:
    main()
