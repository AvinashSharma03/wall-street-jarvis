"""Optional post-build deploy step for scheduled runs.

If DEPLOY_CMD is set in .env, run it after the site is built. The shipped
option is Netlify with DEPLOY_CMD=.venv\\Scripts\\python.exe -m src.deploy_netlify
(needs NETLIFY_AUTH_TOKEN in .env; it creates a site on first run if NETLIFY_SITE_ID is empty). Freebuff Sites uploads
through the Sites deploy step in the Freebuff client, not a local command, so
without DEPLOY_CMD this prints a note and exits 0. The built files stay in
site/ either way.
"""
import subprocess

import config


def main():
    cmd = (config.DEPLOY_CMD or "").strip()
    if not cmd:
        print("Auto-deploy: no DEPLOY_CMD set (see README section 'Auto-deploy'). "
              "The public Freebuff Site still needs its Sites deploy step.")
        return 0
    print(f"Auto-deploy: running {cmd}")
    result = subprocess.run(cmd, shell=True, cwd=config.BASE_DIR)
    if result.returncode != 0:
        print(f"Auto-deploy failed with exit code {result.returncode}.")
        return result.returncode
    print("Auto-deploy finished.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
