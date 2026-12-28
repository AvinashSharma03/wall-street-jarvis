"""Publish site/ to Netlify with the Netlify deploy API (no CLI needed).

Use this as the auto-deploy hook after each scheduled build:

  .env:
    NETLIFY_AUTH_TOKEN=<personal access token>
    NETLIFY_SITE_ID=<site id>   (optional; created on first run if empty)
    NETLIFY_SITE_NAME=<name>    (optional; used when the site is created)
    DEPLOY_CMD=.venv\\Scripts\\python.exe -m src.deploy_netlify

Rename an existing site: python -m src.deploy_netlify --set-name my-name
The site name is the first part of the URL: https://<name>.netlify.app

Without the token it prints a note and exits 0, so the daily build still
succeeds. If the site id is empty, the first run creates a new Netlify site with
the token and writes its id into .env. Run with --dry-run to check the zip size
without uploading.

Netlify free plan is enough for this single static folder. The Freebuff Site
URL is separate and still updates only with the Sites deploy step in Freebuff.
"""
import io
import json
import os
import sys
import time
import urllib.error
import urllib.request
import zipfile

import config

API = "https://api.netlify.com/api/v1"


def _log(msg):
    print(f"Auto-deploy (Netlify): {msg}")


def build_zip(site_dir):
    """Zip everything in site/ at the archive root (what Netlify expects)."""
    buf = io.BytesIO()
    count = 0
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(site_dir):
            dirs.sort()
            files.sort()
            for name in files:
                path = os.path.join(root, name)
                rel = os.path.relpath(path, site_dir).replace(os.sep, "/")
                if rel.startswith(".") or rel.endswith(".tmp"):
                    continue
                zf.write(path, rel)
                count += 1
    return buf.getvalue(), count


def _request(method, path, token, data=None, content_type="application/json",
             timeout=180):
    req = urllib.request.Request(
        API + path, data=data, method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": content_type,
            "User-Agent": "wall-street-jarvis-deploy",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = resp.read()
    return json.loads(body.decode("utf-8")) if body else {}


def create_site(token, name=""):
    """Create a new Netlify site in the default team. Returns the site dict."""
    body = {"name": name} if name else {}
    site = _request("POST", "/sites", token,
                    data=json.dumps(body).encode("utf-8"))
    if not site.get("id"):
        raise RuntimeError(f"Netlify did not return a site id: {site}")
    return site


def rename_site(token, site_id, name):
    """Change the site name (the first part of <name>.netlify.app)."""
    site = _request("PATCH", f"/sites/{site_id}", token,
                    data=json.dumps({"name": name}).encode("utf-8"))
    _log(f"site name set to {site.get('name')!r} ({site.get('ssl_url') or site.get('url', '')})")
    return site


def save_env_value(key, value, env_path):
    """Set KEY=value in the .env file, keeping all other lines."""
    lines = []
    if os.path.isfile(env_path):
        with open(env_path, "r", encoding="utf-8") as fh:
            lines = fh.read().splitlines()
    found = False
    for i, line in enumerate(lines):
        if line.strip().startswith(key + "="):
            lines[i] = f"{key}={value}"
            found = True
    if not found:
        lines.append(f"{key}={value}")
    with open(env_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def publish(site_dir, token, site_id, wait_s=150):
    """Upload site_dir as a new production deploy. Returns the live URL."""
    if not os.path.isfile(os.path.join(site_dir, "index.html")):
        raise RuntimeError("site/index.html not found. Run the build first.")
    payload, count = build_zip(site_dir)
    _log(f"uploading {count} files ({len(payload) / 1e6:.2f} MB)")
    dep = _request("POST", f"/sites/{site_id}/deploys", token,
                   data=payload, content_type="application/zip")
    deploy_id = dep.get("id")
    if not deploy_id:
        raise RuntimeError(f"Netlify did not return a deploy id: {dep}")
    deadline = time.time() + wait_s
    state = dep.get("state")
    while state not in ("ready", "error") and time.time() < deadline:
        time.sleep(3)
        dep = _request("GET", f"/deploys/{deploy_id}", token)
        state = dep.get("state")
    if state != "ready":
        raise RuntimeError(f"deploy {deploy_id} ended in state {state!r}")
    url = dep.get("ssl_url") or dep.get("url") or ""
    _log(f"published deploy {deploy_id}: {url}")
    return url


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    token = os.getenv("NETLIFY_AUTH_TOKEN", "").strip()
    site_id = os.getenv("NETLIFY_SITE_ID", "").strip()
    if "--dry-run" in args:
        payload, count = build_zip(config.SITE_DIR)
        _log(f"dry run: {count} files, {len(payload) / 1e6:.2f} MB ready to upload")
        return 0
    if not token:
        _log("NETLIFY_AUTH_TOKEN is empty in .env. "
             "Skipping publish. See README section 'Auto-deploy'.")
        return 0
    name = os.getenv("NETLIFY_SITE_NAME", "").strip()
    try:
        if not site_id:
            site = create_site(token, name)
            site_id = site["id"]
            save_env_value("NETLIFY_SITE_ID", site_id, os.path.join(config.BASE_DIR, ".env"))
            _log(f"created new site {site_id} ({site.get('ssl_url') or site.get('url', '')})")
        if "--set-name" in args:
            i = args.index("--set-name")
            new_name = args[i + 1] if i + 1 < len(args) else name
            if not new_name:
                raise RuntimeError("give a name: --set-name my-site (lowercase letters, digits, hyphens)")
            rename_site(token, site_id, new_name)
        publish(config.SITE_DIR, token, site_id)
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")[:300]
        _log(f"HTTP {exc.code} from Netlify: {body}")
        return 1
    except Exception as exc:  # noqa: BLE001
        _log(f"failed: {exc}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
