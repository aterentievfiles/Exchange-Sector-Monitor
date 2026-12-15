# Exchange Sector Monitor

The Exchange Sector Monitor covers news, financial results, operating data, history since 2015, business models, technology profiles, investment stories, monthly trading volumes, instruments traded by asset class and a results calendar for about 48 exchange groups, post-trade infrastructures (CCPs, CSDs) and market-data and index providers.

- **Live site:** https://aterentievfiles.github.io/Exchange-Sector-Monitor/
- **Data:** [`data.json`](data.json) — one file with every collection (`companies`, `news`, `events`, `series`, `mix`, `tech`, `story`, `volumes`, `calendar`, `instruments`) plus the last update `status`.
- **Updates** run in Codex on weekday mornings (Moscow time). Codex validates and publishes `data.json` to GitHub. The dashboard displays its `exported_at` date, and `status.last_run` tracks the research lookback.

News summaries are written in our own words and link to their original sources. Figures are as reported by the companies, in reporting currency; check the linked source before relying on any number.

## Files

| File | What it is |
|---|---|
| `index.html` | The monitor page. It loads `data.json` directly. |
| `data.json` | Published knowledge base, keyed by collection and document id. |
| `.nojekyll` | Tells GitHub Pages to serve files as they are. |
| `TASK.md` | Original daily update instructions. The Codex job adapts the research and data rules to GitHub. |
| `scripts/validate.py` | Checks `data.json` and the page before they are published. Runs in the daily update and on every push. |
