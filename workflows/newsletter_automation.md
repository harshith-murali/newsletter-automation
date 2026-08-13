# Workflow: Newsletter Automation

## Objective
Produce a weekly Indian stock market newsletter in a magazine-style layout —
dark title banner, a "stocks to watch" callout box, two-column body sections,
supporting infographics, and a footer — delivered as a formatted Google Doc.

## Scope
- **Market**: Indian equities only (NSE/BSE-listed companies). Do not cover
  US/global markets unless a story is directly about their impact on Indian
  stocks (e.g. Fed decisions moving FII flows into India).
- **Topic**: given by the user each run (e.g. "IT sector earnings", "banking
  stocks this week", or a general "best stocks to watch" recap). If no topic
  is given, default to a general weekly Indian market recap.

## Required Input
- **Topic**: an Indian-market subject or theme
- Optional: desired tone/audience, specific stocks/sectors to include or avoid

## Tools Used
- `WebSearch` / `WebFetch` (built-in) — research, gather current sources and stats
- `tools/generate_infographic.py` — renders bar/line/stat-grid charts from JSON specs
- `tools/google_auth.py` — shared OAuth helper (imported by create_google_doc.py, not run directly)
- `tools/create_google_doc.py` — publishes the magazine-template newsletter to a new Google Doc

## Steps

1. **Clarify scope** (if not already given): which sector/theme, any specific
   stocks to include, tone (default: investor-savvy, concise). Skip if the
   user already gave enough detail.

2. **Research** using `WebSearch`/`WebFetch`:
   - Focus on NSE/BSE-listed companies and Indian market-moving events (RBI
     policy, Nifty/Sensex moves, sector earnings, FII/DII flows)
   - Gather 4-8 credible, recent sources; prefer Indian financial media
     (Economic Times, Moneycontrol, Business Standard, LiveMint, etc.) and
     official sources (NSE/BSE, RBI, company filings) over aggregators
   - Extract concrete facts, stats, and specific stock tickers/price moves
   - Note source names/dates for citations and infographic "source" lines

3. **Pick 4-6 stocks for the watchlist**:
   - Based on the research, select stocks relevant to the week's theme
   - Format as "Company Name (TICKER)", e.g. "Reliance Industries (RELIANCE)"

4. **Draft the newsletter content** per the `create_google_doc.py` schema:
   - `banner`: kicker label (e.g. "WEEKLY WATCH"), and a 1-2 sentence subtitle/hook
   - `watchlist`: heading + the stock list from step 3
   - `sections`: 3-5 entries, each a `{heading, text}` pair — these render two
     per row in the body (e.g. "Why It Moved", "Sector in Focus", "Risks to
     Watch", "What We're Watching Next Week")
   - `footer`: `read_in_detail` (bullet list of tickers/topics), `also_like`
     (related themes), and a `source` line

5. **Generate infographics**:
   - Identify 1-2 places where a chart strengthens the story (index move,
     sector comparison, or a stat-grid of key numbers)
   - Write chart spec JSON per `tools/generate_infographic.py`'s docstring,
     save to `.tmp/`, and render with:
     `.venv/bin/python tools/generate_infographic.py --input .tmp/chart_1.json --output .tmp/chart_1.png`
   - Use real numbers pulled from research — never fabricate stats for a chart
   - List rendered image paths under `images` in the newsletter spec

6. **Assemble the full spec** (see `tools/create_google_doc.py` docstring for
   exact schema) and save to `.tmp/newsletter_spec.json`.

7. **Publish**:
   - Run: `.venv/bin/python tools/create_google_doc.py --input .tmp/newsletter_spec.json`
   - First run of a fresh environment opens a browser for Google OAuth consent
     (cached afterward in `token.json`); in a cloud/unattended run, use the
     connected Google Drive MCP connector instead (see Cloud Run Notes below)
   - The script prints the final Google Doc URL — share this with the user

8. **Wrap up**: tell the user the Doc URL, briefly summarize what was covered,
   and mention which stats/sources drove each infographic and watchlist pick.

## Edge Cases & Notes
- If `credentials.json` is missing (local run), stop and tell the user to
  complete Google Cloud OAuth setup before continuing.
- If research turns up conflicting numbers across sources, prefer the most
  recent and most authoritative source, and note the discrepancy to the user.
- If no chart-worthy data emerges from research, ship with fewer/zero
  infographics — don't fabricate numbers to fill a chart.
- Never recommend a stock as a "buy" — the watchlist is informational
  ("stocks in the news this week"), not investment advice. Keep language
  descriptive, not prescriptive.
- Keep chart specs and the doc spec in `.tmp/` — disposable, regenerated each run.
- Uploaded chart images are set to "anyone with the link can view" on Drive so
  they render inline in the Doc. Flag this to the user if content is sensitive.

## Cloud Run Notes (scheduled routine)
- The weekly cloud routine (repo: newsletter-automation on GitHub) has no
  local `credentials.json`/`token.json` — it uses the connected "Google
  Drive" MCP connector tools instead of `tools/create_google_doc.py`'s direct
  API calls. Replicate the same template structure (banner, watchlist,
  sections, images, footer) as closely as the connector's tools allow.
- The routine asks the user for the week's topic and waits for a reply before
  researching — it does not run fully unattended.

### OAuth troubleshooting (learned 2026-08-13, local runs only)
- **"invalid scope / refers to a newer scope outside this legacy API"**: the
  `documents` and `drive.file` scope strings themselves are valid, but Google's
  OAuth consent screen (Testing mode) requires them to be added *explicitly* on
  the consent screen's Scopes/Data Access step — not just requested by the code.
  Fix: Google Cloud Console → APIs & Services → OAuth consent screen → Data
  Access → Add or Remove Scopes → manually paste in both scope URLs → Save.
- **"Access blocked... Error 403: access_denied"**: the signing-in Google account
  isn't on the app's Test users list. Fix: same OAuth consent screen → Test users
  → Add Users → add the exact email being used to sign in. Takes effect almost
  immediately, but if a retry still fails, delete `token.json` and rerun to force
  a fresh consent flow rather than reusing a half-completed auth attempt.
- Always confirm the test user is added under the **same Cloud project** that
  issued `credentials.json` (check `client_id`/`project_id` inside the file) —
  adding it under the wrong project silently does nothing.
- If a `create_google_doc.py` run is killed mid-consent (e.g. retried too early),
  kill any lingering `create_google_doc.py` process and delete `token.json`
  before rerunning — a stale local callback server can eat the next attempt.

## Template Reference
Layout modeled on a print-style stock-watch newsletter: dark banner with
title/kicker/subtitle, a shaded "stocks to watch" callout box (with optional
photo), a two-column body of short themed sections, supporting chart images,
and a shaded footer with "Read in Detail" / "You May Also Like" bullet lists
plus a source line. Google Docs can't do true multi-column full-bleed layout,
so this is approximated with paragraph shading and a borderless table —
close in spirit, not pixel-identical.
