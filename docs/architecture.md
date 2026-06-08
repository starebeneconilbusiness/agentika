# Architecture

## Overview

agentika is a multi-agent system built on three layers:

```
┌─────────────────────────────────────────────────────────┐
│  OPERATOR LAYER                                          │
│  Hermes (default profile) — the human-facing interface   │
│  Receives business descriptions, monitors all clients    │
└──────────────────────────┬──────────────────────────────┘
                           │ Paperclip API
┌──────────────────────────▼──────────────────────────────┐
│  ORCHESTRATION LAYER                                     │
│  Paperclip — multi-client board, task routing,           │
│  agent heartbeats, approval gates, budget tracking       │
└──────────┬──────────────────────┬───────────────────────┘
           │                      │
┌──────────▼──────┐    ┌──────────▼──────────────────────┐
│  MARKETING TEAM │    │  TECH TEAM                       │
│  Strategist     │    │  Coder                           │
│  Copywriter     │    │  QA                              │
│  Visual Creator │    │  DevOps                          │
│  Publisher      │    │  Research                        │
│  Work Hunter    │    │                                  │
└──────────┬──────┘    └──────────────────────────────────┘
           │ n8n MCP / Brevo MCP / Canva MCP / xurl
┌──────────▼──────────────────────────────────────────────┐
│  DISTRIBUTION LAYER                                      │
│  LinkedIn / Instagram / TikTok / Facebook / YouTube      │
│  Email (Brevo) / X (xurl) / Blog                        │
└─────────────────────────────────────────────────────────┘
```

## Data flow: client onboarding

```
1. Operator describes business to Hermes
   ↓
2. Onboarding skill extracts: industry, product, audience, budget, goals
   ↓
3. Research agent performs competitive landscape analysis
   ↓
4. Strategist creates client project in Paperclip
   ↓
5. Strategist produces 30-day campaign plan
   ↓
6. Strategist creates content briefs → assigns to Copywriter + Visual Creator
   ↓
7. Copywriter + Visual Creator produce assets in parallel
   ↓
8. Strategist reviews and approves
   ↓
9. Publisher distributes on schedule
   ↓
10. n8n collects performance metrics
    ↓
11. Strategist reads metrics → optimises plan → repeat from step 6
```

## Data flow: ongoing campaign loop

```
Every Monday:
  Strategist wakes → reads performance metrics → identifies top/bottom performers
  → adjusts topic/channel/format mix
  → creates new content briefs for the week
  → assigns to Copywriter + Visual Creator

Daily:
  Publisher wakes → checks scheduled content → publishes approved posts
  → logs post URLs in Paperclip

On demand:
  Work Hunter wakes → finds new prospects
  → runs personalised outreach
  → hands qualified leads to operator

On demand:
  Visual Creator wakes → receives production brief
  → selects tool (Canva/Higgsfield/Suno/ElevenLabs)
  → produces assets → hands to Publisher
```

## Agent communication protocol

Agents communicate exclusively through Paperclip:
- **Task comments** — passing briefs, assets, approvals
- **Child issues** — breaking large tasks into parallel workstreams
- **Status transitions** — `todo → in_progress → in_review → done`
- **Blocked status** — naming the blocker and the person who must unblock

Agents never communicate via external channels (Slack, email) during normal operation. All decisions are traceable through Paperclip.

## Budget governance

The Strategist enforces the spending ladder before any paid spend:

```python
# Pseudo-code: Strategist budget check
if tier_0_running_for < 14_days:
    reject_paid_spend()
elif tier_0_engagement_rate < baseline:
    optimise_organic_first()
elif budget_remaining > 0 and roi_proven:
    approve_tier_1_spend()
```

Budget is tracked per client in Paperclip using task labels and a dedicated budget ledger issue.

## Multi-client isolation

Each client has:
- A dedicated Paperclip project
- A dedicated budget ledger
- Its own content calendar
- Its own analytics dashboard (n8n)
- Its own Brevo contact list

Agents are shared across clients. The Strategist operates across multiple client projects per heartbeat, prioritising by: deadline → budget utilisation → engagement trend.

## Tool selection logic (Visual Creator)

```
Brief received
  ↓
Needs brand template? → Canva MCP
  ↓ no
Needs AI-generated image? → ComfyUI (free/local) → fal.ai (fallback)
  ↓ no
Needs AI video? → Higgsfield (cinematic) → fal.ai (alternative)
  ↓ no
Needs background music? → Suno (generate original)
  ↓ no
Needs voiceover? → ElevenLabs (brand voice profile)
  ↓
All outputs → ffmpeg (final assembly and format conversion)
```

Cost is always considered: free tools first, paid only when the output quality requires it.
