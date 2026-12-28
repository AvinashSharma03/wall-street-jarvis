# Agent notes for this project

## Public site changes

The public site is hosted on Netlify (see README section "Auto-deploy (Netlify)").

After any change to page code or text in `src/site_template.py` or `src/site.py`
(and after any data refresh you want to publish), run both commands:

```
.venv/Scripts/python.exe -m src.site
.venv/Scripts/python.exe -m src.deploy_netlify
```

The second command uploads `site/` to Netlify and prints the live URL.
The Freebuff Site link does not update with this command. It updates only
through a Freebuff Sites deploy in the Freebuff client.

Scheduled runs (`refresh_daily.bat`, `run_weekly.ps1`) rebuild and call
`src.deploy_after_run`, so they do not need these steps by hand.

## Rules that must not change without a request

- v3 live rule (Nifty gate, 52-week high, 50DMA, rank by `dh`, 6% target,
  18% trailing stop from peak close, 18-day cap) and the call log.
- v4 is a watchlist test only. It makes no calls.
- Old calls keep their saved target/stop/cap settings.
