# SH999PLiE Studio

Read-only owner audit for SH999PLiE: YouTube Data API v3, Analytics API v2 and a local Streamlit dashboard. No video metadata updates, uploads or publishing functions. The purpose is to inform evidence-based hidden-history SEO, AEO and GEO proposals, not to guarantee rankings or views.

## One-time setup on Windows

1. In [Google Cloud Console](https://console.cloud.google.com/apis/library), create/select your own project and enable **YouTube Data API v3** and **YouTube Analytics API**.
2. Configure Google's OAuth consent screen for your account (add your own account as a test user if required). Create a **Desktop app** OAuth client and download its JSON file. Keep it outside this public repository. Do not paste it in chat.
3. Install Python 3.10+ and Git if needed. In PowerShell:

```powershell
git clone https://github.com/RustonRoad/sh999plie-studio.git
cd sh999plie-studio
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe studio.py --oauth-client "C:\path\client_secret.json" --keyword "declassified intelligence documentary" --keyword "Chernobyl hidden history"
.\.venv\Scripts\python.exe -m streamlit run dashboard.py --server.address 127.0.0.1
```

Replace the example JSON path with your actual local path. In the Google consent window, choose the account that manages SH999PLiE. The app verifies the channel ID and uses read-only OAuth scopes. Tokens are held in memory, not saved by the script. Reports stay in the ignored local data directory. Keep the dashboard bound to localhost.

For a public-only audit, create a restricted YouTube Data API key and run `python studio.py --public`. Enter the key at the private prompt. Public mode does not include private analytics. Optional `--days 90` changes report range; repeat `--retention VIDEO_ID` to retrieve retention for selected channel videos.

## Interpretation

- Catalog: titles, descriptions, available tags, public/private status, duration and cumulative view counts.
- Analytics: period views/watch time, average view duration, average percentage viewed, format, traffic sources, search queries and selected-video retention where supported. Shorts formats come from the Analytics API, not a duration guess.
- Competitors: 25 relevance results per keyword, with available public metadata; this is not a ranking tracker, search-volume estimator or complete competitor census. Searches consume API quota.
- Reports can be delayed, incomplete or privacy-filtered. Missing tags are not necessarily absent tags. Compare similar time windows and content formats.
- Review proposed metadata changes in YouTube Studio before editing. No automatic changes are made here.

## Tests

`python -m unittest discover -s tests` runs offline mocked tests. Live API access requires your Google project and authorization.

Upload-Post is a separate connected ChatGPT plugin for optional distribution. It is not a prerequisite for this read-only audit. No additional MCP installation is necessary.
