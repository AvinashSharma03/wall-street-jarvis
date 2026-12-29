# Agent notes for this project

## Public site changes

The public site is hosted on GitHub Pages:
`https://avinashsharma03.github.io/wall-street-jarvis/`.

After any change to page code or text in `src/site_template.py` or `src/site.py`
(and after any data refresh you want to publish), run:

```
.venv/Scripts/python.exe -m src.site
```

Then commit and push to `main`. Pages updates when the GitHub Actions workflow
publishes `site/`: on the next weekday run, or at once from the Actions tab
(Run workflow on "Daily refresh, weekly screen and Pages deploy"). The push
itself does not start a deploy.

The Freebuff Site link does not update with this command. It updates only
through a Freebuff Sites deploy in the Freebuff client.

Scheduled runs (`refresh_daily.bat`, `run_weekly.ps1`) rebuild and call
`src.deploy_after_run`, so they do not need these steps by hand.

## Cloud runs (GitHub Actions)

`.github/workflows/daily-refresh.yml` runs the weekday refresh in the cloud
(15:45 IST main slot, plus backup slots) and deploys `site/` to GitHub Pages.
On Friday it also runs the full weekly screen (`src.main`). Pages uses the
built-in `GITHUB_TOKEN`, so the workflow needs no secrets.

The workflow writes the IST date to `state/ci_last_run.txt` after a good run.
Backup slots stop at once if that file shows today's date. Do not edit or
commit that file by hand.

## Rules that must not change without a request

- v3 live rule (Nifty gate, 52-week high, 50DMA, rank by `dh`, 6% target,
  18% trailing stop from peak close, 18-day cap) and the call log.
- v4 is a watchlist test only. It makes no calls.
- Old calls keep their saved target/stop/cap settings.
