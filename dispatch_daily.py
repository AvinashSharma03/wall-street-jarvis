"""Start the cloud daily refresh now, through the GitHub API.

GitHub's own cron can start late or not at all. Windows Task Scheduler
(task ``WallStreetJarvisDaily``, made by ``register_daily_task.ps1``) runs this
script every weekday at 15:45 IST, and again at 16:30 IST as a backup. The
script asks the GitHub API to start `.github/workflows/daily-refresh.yml` on
`main`. The workflow then does the refresh and deploys to GitHub Pages.

The GitHub token comes from the saved git login (git credential store), the
same one `git push` uses. No token is stored in this folder.
Each run adds a line to cache/dispatch_log.txt.

Use by hand:
    .venv\\Scripts\\python dispatch_daily.py            # after 15:30 IST, Mon-Fri
    .venv\\Scripts\\python dispatch_daily.py --force    # any time
    .venv\\Scripts\\python dispatch_daily.py --dry-run  # check, do not call
"""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

REPO = "AvinashSharma03/wall-street-jarvis"
WORKFLOW_FILE = "daily-refresh.yml"
REF = "main"
API_URL = (f"https://api.github.com/repos/{REPO}/actions/workflows/"
           f"{WORKFLOW_FILE}/dispatches")
ROOT = os.path.dirname(os.path.abspath(__file__))
LOG_FILE = os.path.join(ROOT, "cache", "dispatch_log.txt")
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def log(msg):
    line = f"{dt.datetime.now(IST).strftime('%Y-%m-%d %H:%M:%S')} IST  {msg}"
    print(line)
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")
    except OSError:
        pass


def git_token():
    """Return the saved GitHub token from the git credential store."""
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    res = subprocess.run(
        ["git", "credential", "fill"],
        input="protocol=https\nhost=github.com\n\n",
        capture_output=True, text=True, cwd=ROOT, env=env, timeout=30,
    )
    for line in res.stdout.splitlines():
        if line.startswith("password="):
            return line.split("=", 1)[1].strip()
    return ""


def dispatch(token, mode="auto"):
    """Ask GitHub to start the workflow. Returns the HTTP status (204 = ok)."""
    body = json.dumps({"ref": REF, "inputs": {"mode": mode}}).encode("utf-8")
    req = urllib.request.Request(
        API_URL, data=body, method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "Content-Type": "application/json",
            "User-Agent": "wall-street-jarvis-daily-dispatch",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.status


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    force = "--force" in args
    dry = "--dry-run" in args
    now = dt.datetime.now(IST)
    if not force and now.weekday() >= 5:
        log("Weekend. No dispatch.")
        return 0
    if not force and now.strftime("%H%M") < "1530":
        log("Before 15:30 IST (market close). No dispatch.")
        return 0
    token = git_token()
    if not token:
        log("No GitHub token in the git credential store. Cannot dispatch.")
        return 1
    if dry:
        log(f"Dry run: token found ({len(token)} chars). Would POST {API_URL}")
        return 0
    last = ""
    for attempt in range(1, 4):
        try:
            status = dispatch(token)
            log(f"Dispatch sent (HTTP {status}). The cloud build starts now.")
            return 0
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", "replace")[:200]
            last = f"HTTP {exc.code}: {body}"
        except Exception as exc:  # noqa: BLE001
            last = str(exc)
        log(f"Dispatch attempt {attempt} failed: {last}")
        if attempt < 3:
            time.sleep(20)
    log("Dispatch failed 3 times. Open the Actions tab and run the workflow "
        "by hand.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
