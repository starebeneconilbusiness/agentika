# Changelog

All notable changes to agentika are documented here.

## [0.1.0] — 2026-06-08

### Added

- 10 Hermes agent profiles: operator, coder, qa, devops, research, copywriter, publisher, visual-creator, strategist, work-hunter
- Publish gateway (`gateway/validate.py`) with HMAC authentication, SSRF protection, idempotency, per-client allowlist, rate limiting, kill switch, and budget threshold enforcement
- Onboarding skill (`skills/onboarding/onboard.py`) with AI-assisted intake extraction, dry-run `apply`, and Paperclip project scaffolding
- Cost ledger (`skills/analytics/ledger.py`) with append-only CSV, tier tracking, and summary reporting
- n8n workflows for LinkedIn, Instagram, TikTok, Facebook, YouTube, and Brevo newsletter publishing
- Gateway sub-workflow (`integrations/n8n/workflows/gateway-validate.json`) wired into all 6 publish workflows
- Higgsfield video generation skill (`skills/higgsfield/`)
- Suno music generation skill (`skills/suno/`)
- Setup scripts: `setup/install.sh`, `setup/apply-env.sh`
- Templates: client brief, campaign plan, content calendar
- Examples: local business, SaaS, e-commerce
- GitHub Actions CI: test matrix (Python 3.11/3.12), shellcheck, JSON validation, secret scanning
- Docs: architecture, playbook, onboarding, tools, MVP spec, multi-tenancy spec

### Infrastructure

- Python ≥ 3.11, httpx ≥ 0.27
- SQLite-backed audit log and idempotency store at `~/.hermes/audit/gateway.db`
- Per-client credential isolation at `~/.hermes/clients/{client_id}/`
