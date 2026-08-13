# Workflow: Newsletter Automation

## Objective
Given a topic from the user, research it, write a polished newsletter, generate
supporting data infographics, and deliver the finished piece as a formatted
Google Doc.

## Required Input
- **Topic**: a subject or theme (e.g. "AI agents in healthcare", "Q2 fintech trends")
- Optional: desired tone/audience, target length, specific angle or sources to include

## Tools Used
- `WebSearch` / `WebFetch` (built-in) — research, gather current sources and stats
- `tools/generate_infographic.py` — renders bar/line/stat-grid charts from JSON specs
- `tools/google_auth.py` — shared OAuth helper (imported by create_google_doc.py, not run directly)
- `tools/create_google_doc.py` — pushes the final structured content + images into a new Google Doc

## Steps

1. **Clarify scope** (if not already given): audience, tone, approximate length,
   any specific subtopics to hit or avoid. Skip this if the user already gave
   enough detail to proceed.

2. **Research** using `WebSearch`/`WebFetch`:
   - Gather 4-8 credible, recent sources on the topic
   - Extract concrete facts, stats, quotes, and any numbers suitable for charting
   - Note source names/dates for citations and infographic "source" lines
   - Prefer primary sources and recent reporting (last 6-12 months) over stale content

3. **Draft the newsletter copy**:
   - Structure: catchy title, short intro/hook, 3-5 sections (each with a heading),
     a closing takeaway or "why it matters"
   - Write in the requested tone (default: engaging, concise, informative — not dry)
   - Identify 1-3 places in the draft where a data visual would strengthen the point
     (trend over time, comparison, or a stat-grid of key numbers)

4. **Generate infographics**:
   - For each visual identified in step 3, write a chart spec JSON per the schema
     documented in `tools/generate_infographic.py`'s docstring
   - Save specs to `.tmp/` (e.g. `.tmp/chart_1.json`)
   - Run: `.venv/bin/python tools/generate_infographic.py --input .tmp/chart_1.json --output .tmp/chart_1.png`
   - Use real numbers pulled from research — never fabricate stats for a chart

5. **Assemble the Google Doc spec**:
   - Build a JSON spec per the schema in `tools/create_google_doc.py`'s docstring:
     `title`, and an ordered `blocks` array mixing `heading1`/`heading2`/`paragraph`/
     `bullet`/`image` blocks matching the drafted structure and chart placement
   - Save to `.tmp/newsletter_spec.json`

6. **Publish**:
   - Run: `.venv/bin/python tools/create_google_doc.py --input .tmp/newsletter_spec.json`
   - First run of the session will open a browser for Google OAuth consent
     (cached afterward in `token.json`)
   - The script prints the final Google Doc URL — share this with the user

7. **Wrap up**: tell the user the Doc URL, briefly summarize what was covered,
   and mention which stats/sources drove each infographic.

## Edge Cases & Notes
- If `credentials.json` is missing, stop and tell the user to complete the Google
  Cloud OAuth setup (see project setup notes) before continuing.
- If research turns up conflicting numbers across sources, prefer the most recent
  and most authoritative source, and note the discrepancy to the user rather than
  silently picking one.
- If no chart-worthy data emerges from research, it's fine to ship a newsletter
  with fewer or zero infographics — don't fabricate numbers to fill a chart.
- Keep infographic chart specs and the doc spec in `.tmp/` — they're disposable
  and regenerated each run.
- Uploaded chart images are set to "anyone with the link can view" on Drive so
  they render inline in the Doc. Flag this to the user if the content is sensitive.

### OAuth troubleshooting (learned 2026-08-13)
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

## Open Questions / Future Improvements
- Tech stack currently: WebSearch (research) + matplotlib (charts) + Google Docs
  API (delivery). See suggestions below for optional upgrades.
