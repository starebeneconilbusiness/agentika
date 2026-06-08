# agentika

> An agentic marketing agency. Describe your business. The system handles the rest.

**Mantra: massima resa con la minima spesa.**  
Maximum output, minimum spend — every decision the system makes is governed by this principle.

---

## What is agentika?

agentika is an open-source framework for running an AI-native marketing agency. It is not a SaaS tool. It is a system you deploy yourself, on your own infrastructure, using open-source software and affordable external APIs.

You describe a client's business to the system. The system:

1. Analyses the competitive landscape and audience
2. Designs the optimal content and channel strategy
3. Produces content (copy, images, video, audio)
4. Publishes across all configured channels
5. Measures what works and optimises continuously

You can manage multiple clients in parallel. Each client has its own campaign board, budget, and analytics loop.

---

## Core stack (all open-source or free tier)

| Layer | Tool | Cost |
|-------|------|------|
| Agent runtime | [Hermes Agent](https://github.com/NousResearch/hermes-agent) | Free |
| Orchestration board | [Paperclip](https://paperclip.ai) | Free self-hosted |
| Workflow automation | [n8n](https://n8n.io) | Free self-hosted |
| Email marketing | [Brevo](https://brevo.com) | Free up to 300 emails/day |
| Design | [Canva](https://canva.com) | Free tier |
| Video generation | [Higgsfield](https://higgsfield.ai) | Pay per use |
| Music generation | [Suno](https://suno.com) | Free tier + pay per use |
| Image generation | [ComfyUI](https://github.com/comfyanonymous/ComfyUI) | Free (local) |
| Voice synthesis | [ElevenLabs](https://elevenlabs.io) | Free tier |
| Social publishing | n8n workflows | Free (self-hosted) |

**Estimated monthly cost to run a full client campaign:** $0–30 USD depending on volume.

---

## Agent team

### Marketing agents
| Agent | Role | Primary tools |
|-------|------|--------------|
| **Strategist** | Plans campaigns, measures performance, briefs the team | n8n MCP, Canva MCP |
| **Copywriter** | Writes all text: posts, captions, newsletters, scripts, SEO | Brevo MCP, humanizer skill |
| **Visual Creator** | Produces images, video, audio assets | Canva, Higgsfield, Suno, ElevenLabs, ffmpeg |
| **Publisher** | Distributes content across all channels on schedule | n8n MCP, Brevo MCP, xurl |
| **Work Hunter** | Finds leads, runs outreach, manages prospect pipeline | xurl, n8n MCP |

### Tech agents (infrastructure support)
| Agent | Role |
|-------|------|
| **Coder** | Builds automation, integrations, landing pages |
| **QA** | Tests campaigns, verifies publishing, checks links |
| **DevOps** | Manages infra, deployments, uptime |
| **Research** | Deep research on trends, competitors, audiences |

---

## Quick start

```bash
# 1. Clone
git clone https://github.com/<your-org>/agentika
cd agentika

# 2. Install dependencies and create all Hermes profiles
./setup/install.sh

# 3. Configure your API keys
cp setup/.env.example setup/.env
# Edit setup/.env with your keys

# 4. Apply keys to all profiles
./setup/apply-env.sh

# 5. Start Hermes (default operator profile)
hermes

# 6. Onboard your first client
# In Hermes: "onboard a new client" → follow the intake flow
```

---

## Onboarding a client

The system has a built-in onboarding skill. Just describe the business:

```
hermes: Onboard a new client.
        Business: artisan bakery in Milan, 3 locations.
        Products: sourdough bread, pastries, specialty coffee.
        Goal: grow foot traffic and Instagram following.
        Budget: €200/month for content production.
```

The Strategist agent will:
- Research the competitive landscape
- Identify the 2–3 best channels for this business type and budget
- Design a 30-day content calendar
- Brief Copywriter and Visual Creator with specific assignments
- Schedule Publisher with posting cadence

---

## The "massima resa minima spesa" playbook

Every strategic decision follows this spending ladder:

```
Tier 0 — Free (always start here)
  Organic social content
  Email to existing list (Brevo free tier)
  SEO articles (no distribution cost)
  Community engagement, replies, DMs

Tier 1 — Low cost ($0–10/month per client)
  AI-generated images (ComfyUI local or fal.ai micro-credits)
  AI video clips (Higgsfield, Suno — pay per use)
  ElevenLabs voiceovers (free tier first)

Tier 2 — Paid only when Tier 0+1 ROI is proven ($10–50/month)
  Paid social amplification (boost top-performing organic posts only)
  Premium design assets (Canva Pro features when needed)

Tier 3 — Scale (when unit economics are validated)
  Paid acquisition campaigns
  Influencer partnerships
  Sponsored content
```

The Strategist agent will never recommend Tier 2+ spend unless Tier 0 and Tier 1 content has been running for at least 2 weeks with measurable results.

---

## Multi-client management

Each client lives in its own Paperclip project. The operator Hermes profile has visibility across all clients.

```
Hermes (operator)
└── Paperclip
    ├── Client A: Bakery Milan
    │   ├── Strategist → working on weekly calendar
    │   ├── Copywriter → drafting 5 posts
    │   └── Publisher → scheduled for next 7 days
    ├── Client B: SaaS startup
    │   ├── Strategist → running competitive analysis
    │   └── Work Hunter → prospecting LinkedIn
    └── Client C: E-commerce fashion
        └── Visual Creator → producing reel batch
```

---

## Project structure

```
agentika/
├── README.md
├── docs/
│   ├── architecture.md        # System design and data flow
│   ├── onboarding.md          # How to onboard a client
│   ├── playbook.md            # The massima resa minima spesa playbook
│   ├── tools.md               # Tool setup and cost guide
│   └── multi-client.md        # Managing multiple clients
├── setup/
│   ├── install.sh             # One-command setup
│   ├── apply-env.sh           # Apply env vars to all profiles
│   ├── .env.example           # All required env vars
│   ├── hermes-profiles/       # SOUL.md templates for each agent
│   └── paperclip-agents/      # AGENTS.md templates for Paperclip
├── skills/
│   ├── onboarding/            # Client intake skill
│   ├── higgsfield/            # Higgsfield video generation
│   └── suno/                  # Suno music generation
├── integrations/
│   ├── brevo/                 # Brevo setup and usage
│   ├── canva/                 # Canva MCP setup
│   └── n8n/                   # n8n workflow templates
├── templates/
│   ├── client-brief.md        # Client intake template
│   ├── campaign-plan.md       # Campaign plan template
│   └── content-calendar.md    # Weekly content calendar
└── examples/
    ├── saas/                  # Example: SaaS product campaign
    ├── ecommerce/             # Example: e-commerce campaign
    └── local-business/        # Example: local business campaign
```

---

## Contributing

agentika is built on the belief that a small team with the right AI tools can outperform a traditional marketing agency at a fraction of the cost.

Contributions welcome:
- New agent role templates (PR agent, Customer Success agent, etc.)
- n8n workflow templates for new platforms
- New skills (new AI tools, new integrations)
- Example campaigns for different business types
- Translations

See [CONTRIBUTING.md](CONTRIBUTING.md).

---

## License

MIT — use it, fork it, build on it.
