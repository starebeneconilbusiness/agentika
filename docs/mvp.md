# MVP Definition

> Architecture decision record for agentika v0.1.

## Decision

The v0.1 MVP is a **single-client, single-channel, dry-run-by-default** flow that demonstrates the full agentika loop with zero mandatory paid API usage.

---

## Golden path (v0.1)

```
1. Operator describes a client (CLI or Hermes prompt)
   ↓
2. Onboarding skill extracts structured intake → validates → asks for missing fields
   ↓
3. Operator reviews and confirms the intake
   ↓
4. Strategist produces 30-day plan + week 1 calendar
   ↓
5. Copywriter produces 3 LinkedIn posts (text only)
   ↓
6. Operator approves each post (explicit --approve flag or Paperclip status)
   ↓
7. Publisher sends posts to LinkedIn via n8n workflow
   (dry-run by default — prints what would be sent without calling the API)
   ↓
8. Publisher sends 1 newsletter via Brevo (dry-run by default)
   ↓
9. Analytics: stub report with cost = €0 for organic-only content
   ↓
10. Weekly report produced: top performers, recommendations, budget status
```

---

## In scope (v0.1)

| Feature | Status |
|---------|--------|
| Structured onboarding (analyze, questions, plan, dry-run, apply) | ✅ required |
| LinkedIn text posts (one channel only) | ✅ required |
| Email newsletter via Brevo | ✅ required |
| Dry-run mode for all external actions | ✅ required, default |
| Approval gate before publishing | ✅ required |
| Gateway auth + idempotency on webhooks | ✅ required |
| Cost ledger (even if €0 for Tier 0) | ✅ required |
| Weekly report with recommendations | ✅ required |
| Single client only | ✅ required |

---

## Deferred (post v0.1)

| Feature | Reason |
|---------|--------|
| Instagram, TikTok, Facebook, YouTube | Reduce scope, prove one channel first |
| Visual Creator (images, video, audio) | Requires paid APIs — not mandatory for MVP |
| Work Hunter (lead outreach) | Secondary capability |
| Multi-client support | Single client must be robust first |
| Paid Tier 2+ spend | Only after Tier 0 ROI proven |
| TikTok, YouTube n8n workflows | Deferred with channels |
| Research agent | Manual research acceptable for MVP |

---

## Primary user persona (v0.1)

A solo operator running 1 client — likely a local business or early-stage startup. They are comfortable with:
- Running a terminal
- Setting up environment variables
- Creating a Brevo account
- Creating a LinkedIn Developer app

They do NOT need to know about: n8n internals, Docker, Paperclip architecture.

---

## Acceptance criteria

A release is MVP-ready when ALL of the following pass:

```
[ ] Clean checkout + ./setup/install.sh completes without errors
[ ] onboard.py analyze --business "..." produces schema-valid output
[ ] onboard.py questions returns only missing required fields
[ ] onboard.py apply --dry-run produces Paperclip task JSON without writing
[ ] A LinkedIn text post passes gateway validation and is dry-run published
[ ] A Brevo newsletter passes gateway validation and is dry-run sent
[ ] Cost ledger records €0 for a Tier 0 organic run
[ ] Weekly report produces top/bottom performers with evidence
[ ] No test performs a real publication or paid action
[ ] CI passes on a clean runner
```

---

## Definition of "dry-run"

Every external write (publish, send email, paid spend) must support a `--dry-run` flag or `AGENTIKA_DRY_RUN=true` environment variable. In dry-run mode:
- All external API calls are skipped
- The request payload is printed to stdout as JSON
- The function returns `{ "dry_run": true, "would_send": { ... } }`
- No idempotency key is consumed
- No audit record is written as "executed" (written as "dry_run" instead)

Dry-run is the **default** until the operator explicitly activates live mode.

---

## Release milestone

**v0.1 alpha** — single-client LinkedIn + email loop, dry-run default, CI green.

Version scheme: `MAJOR.MINOR.PATCH` following semver.  
v0.1.0 is the first alpha. v0.2.0 adds Instagram. v1.0.0 is multi-client production-ready.
