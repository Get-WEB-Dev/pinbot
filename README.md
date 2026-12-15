# Pinbot

Pinbot is an early MVP for cloud-scheduled Pinterest content generation and publishing.

## Current workflow
1. GitHub Actions runs `.github/workflows/generate.yml`.
2. `generate.py` selects up to three least-recently-used topics, generates Pin copy with Gemini, renders a poster, uploads it to Supabase Storage, and creates a pending Pin record.
3. Review and approve Pins in `docs/index.html`.
4. `.github/workflows/publish.yml` runs three times daily (UTC) and publishes at most one approved Pin per run.
5. Status and errors are recorded in Supabase; optional alerts use ntfy.

## Status
This is not production-ready yet. The current topic bank contains placeholders and must not be used for live health content. The poster template does not yet source licensed photographs. Duplicate detection, publishing reconciliation, dashboard configuration and end-to-end tests remain to be completed.

## Setup
- Python 3.12
- Supabase project and Storage bucket named `posters`
- Gemini API key
- Pinterest developer app with approved API access and OAuth redirect URI `http://localhost:8080/callback`
- GitHub Actions enabled

Install:
```bash
pip install -r requirements.txt
playwright install chromium
```

Apply `supabase/schema.sql` in Supabase SQL Editor, then configure GitHub Actions secrets:
`SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `GEMINI_API_KEY`, `PINTEREST_APP_ID`, `PINTEREST_APP_SECRET`, `PINTEREST_BOARD_ID`, `TOKEN_ENC_KEY`. Set `NTFY_TOPIC` for optional alerts.

Never put the Supabase service-role key, Pinterest secret, Gemini key or token encryption key in browser code. The dashboard must use only the Supabase anon key with authenticated admin-only RLS policies.

See `.env.example` for local configuration and `supabase/schema.sql` for the initial schema. GitHub Actions cron times are UTC.
