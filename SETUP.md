# DevRoom setup

An original animated pixel-art GitHub profile for KareemCodez.

## Deploy to GitHub (no paid services or personal tokens required)

1. Sign in to GitHub and create a **public** repository named exactly **KareemCodez** under your KareemCodez account. If it already exists, clone it; do not overwrite your existing README without backing it up.
2. Extract this ZIP. Copy the contents of the DevRoom folder, **including the hidden .github folder**, into the repository. If you have an existing profile README, merge the centered image block and links into it instead of deleting your content.
3. Commit and push to the default branch (normally main). For an existing cloned repository:
   ```bash
   git add README.md SETUP.md requirements.txt .gitignore scripts tests assets .github
   git commit -m "feat: add animated DevRoom profile"
   git push
   ```
4. In GitHub, open the repository's **Settings → Actions → General**. Ensure Actions are enabled and the workflow is permitted to write repository contents. The YAML requests only contents: write. A branch protection rule that prevents bot pushes must be adjusted by you or the workflow will fail.
5. Open **Actions → Refresh DevRoom → Run workflow**, using the default branch. Wait for the green check and visit https://github.com/KareemCodez.

The checked-in initial image uses the last successfully fetched Cairo weather and public-commit snapshot if current API access is unavailable. The first successful workflow refreshes it; no demo data is committed to the profile assets.

## Run locally

Requires Python 3.11 or newer. In Windows PowerShell:

```powershell
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe scripts/generate.py
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Linux/macOS:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/generate.py
.venv/bin/python -m unittest discover -s tests -v
```

Open assets/devroom.gif in your browser. A separate static PNG is also generated.

## Preview different conditions

These commands use clearly labeled **fictional commits and sample weather**, never the live cache:

```bash
python scripts/generate.py --demo day --output preview/day
python scripts/generate.py --demo night --output preview/night
python scripts/generate.py --demo rain --output preview/rain
python scripts/generate.py --demo dusk --output preview/dusk
python scripts/generate.py --offline
```

## How it works

- The generator paints original sprites, furniture, textures, and a stylized Cairo skyline in Python/Pillow. Artwork is rendered on an 800×450 grid and enlarged 2× with nearest-neighbor sampling; text is rendered at native output resolution. No downloaded art, scripts in the README, web hosting, or other assets are needed.
- The 1600×900 GIF has 120 frames at 60 ms each (16.67 FPS) and loops forever. The orange kitten walks, runs, pauses, jumps, and follows rolling yarn; the gray kitten breathes, stretches, flicks its ears and tail, and dreams. Weather-related precipitation, clouds, stars, and the terminal cursor also animate.
- Every 30 minutes, at minutes 07 and 37 UTC, Actions fetches current weather and four recent *indexed* public default-branch commits authored by your GitHub account. Commit searches may lag or miss work on unmerged branches, inaccessible repositories or commits whose author is not linked to your account.
- The clock is rendered using the IANA Africa/Cairo time zone (including DST). Current weather, sunrise and sunset are from [Open-Meteo](https://open-meteo.com/en/docs), using central Cairo coordinates rather than any personal address.
- The GitHub API searches public commits only. A default Actions GITHUB_TOKEN is used where available; manual local runs are anonymous by default. If GitHub rejects a scoped Actions token, the public-only search is retried anonymously. No PAT is required.
- If either API fails, the last successful response is retained in assets/cache.json and that source is marked cached. If no cache exists, the graphic explicitly says the source is unavailable. Time-of-day selection falls back to approximate Cairo day/night hours if today's sunrise/sunset is missing. Cached weather may be out of date.
- The clock and weather are snapshots, not real-time streams; GitHub may delay scheduled workflows or cache the displayed image. The kitten animations run independently of updates.
- Each refresh changes tracked image assets, so the Git history will grow over time. The bot's generated refresh commits are excluded from the board. You can edit the cron to hourly if you prefer fewer updates (e.g. '7 * * * *').
- For the intended personal, public profile, GitHub-hosted Actions and the non-commercial Open-Meteo API do not require a paid service. Observe service limits and terms. No private commit information or token is saved.

## Customize

- scripts/generate.py: Cairo coordinates, data fetch/cache, output validation. scripts/art.py: room illustration, palette, cat sprites, native-resolution typography and animation timing.
- .github/workflows/devroom.yml: refresh frequency.
- README.md: wording and profile links.
- Use --user USERNAME to change the commit author in local rendering; Actions uses the repository owner. Other identity labels are designed for Kareem.

## Troubleshooting

- **Waiting for GitHub sync / Weather unavailable:** run the workflow, then inspect the Render current room step. A failed external request does not crash the render; the step prints a diagnostic.
- **403 on push:** check workflow write permission and branch protection.
- **No animation:** ensure README points to the GIF, not the PNG. Some viewers or reduced-motion settings display only one frame.
- **Scheduling delayed:** Actions does not guarantee an exact run time. Enable or run the workflow manually if needed.
- **No recent commits:** commit search is indexed and searches default branches only. Check that your commits use an email associated with your account and are visible publicly.

## Technical references

- [GitHub Commit Search REST API](https://docs.github.com/en/rest/search/search#search-commits)
- [GitHub Actions workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax)
- [Open-Meteo forecast API](https://open-meteo.com/en/docs)
