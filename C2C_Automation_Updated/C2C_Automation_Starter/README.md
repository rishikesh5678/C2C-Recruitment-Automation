# C2C Recruitment Automation Starter

A modular, review-ready starter for collecting and processing recruiter/job posts.

## Current capabilities
- Reads posts from a local JSON or CSV export.
- Searches for any of these terms: `Java Developer`, `C2C`, `Bench`, `Sales`, `W2`, `Full-Time`, `Hotlist`.
- Separately checks whether a post is within the last 24 hours and appears US-based.
- Extracts email addresses and a likely recruiter name.
- Writes all processed posts to `output/recruiters.csv`.
- Does **not** log in to LinkedIn, bypass platform controls, or send emails.

## Requirements
- Python 3.10 or newer
- No third-party packages required

## Run
From this folder:

```bash
python main.py
```

Choose JSON or CSV input when prompted. A sample JSON file is provided at `data/sample_posts.json`.

You can also pass a file path:

```bash
python main.py data/sample_posts.json
python main.py data/your_export.csv
```

## Input format

JSON: a list of post objects with fields such as `text`, `author`, `location`, `posted_at`, and `post_url`.

CSV: columns may include `text`, `author`, `location`, `posted_at`, and `post_url`.

`posted_at` should be an ISO-8601 timestamp, ideally including a timezone offset, e.g. `2026-12-10T08:00:00+00:00`.

## Important
The current provider is a local-file provider for testing. To collect live LinkedIn posts, the internship team must provide an approved API/provider and its documentation/credentials. Do not put passwords, session cookies, or API keys in source code. Email delivery remains disabled; use the generated CSV for review until the team provides an approved email template and explicit sending approval.

## LinkedIn integration status

`src/linkedin_provider.py` now defines the interface for a future approved
LinkedIn data provider. It is intentionally a scaffold: live collection cannot
be enabled until the internship team supplies an approved provider, API
documentation, permitted endpoints, and credentials. The local JSON/CSV
provider remains available for testing the pipeline.

## Email draft preview

After running the post pipeline, preview a personalized draft for a qualified
record with:

```bash
python preview_outreach.py
```

The preview uses technology terms found in the post and checks
`output/email_sent_history.csv` before drafting. It does not send email.
Gmail delivery helpers are in `src/gmail_sender.py`; sending is disabled by
default and requires local Gmail App Password configuration plus explicit
confirmation. Never share credentials in chat or commit them to source control.
