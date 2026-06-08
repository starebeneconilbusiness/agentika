# Tools Guide

Complete reference for every tool used in agentika — what it does, how to get it, what it costs.

---

## Core infrastructure (self-hosted)

### Hermes Agent
- **What:** Local AI agent runtime with persistent profiles, skills, and MCP support
- **Install:** Follow [NousResearch/hermes-agent](https://github.com/NousResearch/hermes-agent) installation guide
- **Cost:** Free
- **Required env vars:** None (per-profile config)

### Paperclip
- **What:** Multi-agent orchestration board running locally
- **Install:** Follow Paperclip documentation
- **URL:** `http://127.0.0.1:3100` (default)
- **Cost:** Free self-hosted
- **Required env vars:** `PAPERCLIP_API_KEY`

### n8n
- **What:** Workflow automation for social media publishing and analytics
- **Install:** `docker compose up` (see `integrations/n8n/`)
- **Cost:** Free self-hosted
- **Required env vars:** `MCP_N8N_MCP_API_URL`, `MCP_N8N_MCP_API_KEY`

---

## Email marketing

### Brevo
- **What:** Email campaign management, newsletter sending, contact lists
- **Free tier:** 300 emails/day, unlimited contacts
- **Paid:** From €25/month for 20,000 emails
- **MCP package:** `@houtini/brevo-mcp` (npm)
- **API docs:** https://developers.brevo.com
- **Required env vars:** `BREVO_API_KEY`
- **Get API key:** Brevo dashboard → Settings → API Keys

```bash
# Install MCP
npm install -g @houtini/brevo-mcp

# Test connection
BREVO_API_KEY=your_key npx @houtini/brevo-mcp test
```

---

## Design and visuals

### Canva
- **What:** Brand template creation, design asset management
- **Free tier:** Generous free tier for basic design
- **MCP package:** `@mcp_factory/canva-mcp-server` (npm)
- **Required env vars:** `CANVA_CLIENT_ID`, `CANVA_CLIENT_SECRET`
- **Get credentials:** Canva Developer Portal → Create app

```bash
npm install -g @mcp_factory/canva-mcp-server
```

### ComfyUI (local image generation)
- **What:** Local AI image generation — completely free, runs on GPU
- **Install:** `pip install comfy-cli && comfy install`
- **Cost:** Free (requires NVIDIA GPU recommended)
- **API:** `http://localhost:8188` (default)

```bash
pip install comfy-cli
comfy install --skip-torch-or-directml
comfy launch
```

### fal.ai (cloud image/video generation)
- **What:** Cloud API for Flux, ControlNet, and other models — fallback when ComfyUI is unavailable
- **Pricing:** ~$0.01–0.05 per image, ~$0.10–0.50 per video clip
- **Install:** `pip install fal-client`
- **Required env vars:** `FAL_KEY`
- **Get API key:** https://fal.ai/dashboard/keys

```bash
pip install fal-client
```

---

## Video production

### Higgsfield
- **What:** Cinematic AI video generation from text prompt or image
- **Pricing:** Pay per use, ~$0.05–0.50 per clip
- **API:** `https://api.higgsfield.ai/v1`
- **Required env vars:** `HIGGSFIELD_API_KEY`
- **Skill location:** `skills/higgsfield/`

```bash
# Test the skill
python skills/higgsfield/scripts/higgsfield.py generate \
  --prompt "Product on clean white background, cinematic lighting" \
  --output test-video.mp4
```

### ffmpeg
- **What:** Video/audio editing, format conversion, assembly
- **Install:** `sudo apt install ffmpeg` (Linux) or `brew install ffmpeg` (macOS)
- **Cost:** Free (open source)

```bash
# Verify installation
ffmpeg -version
```

### Remotion (programmatic video)
- **What:** Create videos using React components — good for data-driven or templated video
- **Install:** `npx create-video@latest`
- **Cost:** Free (open source)

---

## Audio

### Suno
- **What:** AI-generated original music — background tracks, jingles
- **Free tier:** Limited generations per day
- **API:** `https://api.sunoaiapi.com/api/v1`
- **Required env vars:** `SUNO_API_KEY`
- **Skill location:** `skills/suno/`

```bash
# Test the skill
python skills/suno/scripts/suno.py generate \
  --prompt "Upbeat background music for a bakery Instagram reel" \
  --output background.mp3
```

### ElevenLabs
- **What:** Text-to-speech with custom voice profiles — brand voice consistency
- **Free tier:** 10,000 characters/month
- **Paid:** From $5/month for 30,000 characters
- **Install:** `pip install elevenlabs`
- **Required env vars:** `ELEVENLABS_API_KEY`
- **Get API key:** https://elevenlabs.io/app/settings/api-keys

```bash
pip install elevenlabs

# Test
elevenlabs text-to-speech \
  --voice-id <voice_id> \
  --text "Hello, welcome to our store." \
  --output welcome.mp3
```

---

## Social publishing

### n8n workflows
- **What:** Workflow automation for publishing to LinkedIn, Instagram, TikTok, Facebook, YouTube
- **Access:** Via n8n MCP (Hermes calls workflows by name)
- **Setup:** See `integrations/n8n/README.md`
- **Cost:** Free (self-hosted)

Required workflows to create in your n8n instance:
- `publish-linkedin`
- `publish-instagram`
- `publish-tiktok`
- `publish-facebook`
- `publish-youtube`
- `send-newsletter`

### xurl (X/Twitter CLI)
- **What:** Official X Developer Platform CLI for posting to X/Twitter
- **Install:** Download from https://github.com/xdevplatform/xurl/releases
- **Cost:** Free (X API free tier)
- **Setup:** `xurl auth login`

```bash
# Download and install
# Linux:
curl -L https://github.com/xdevplatform/xurl/releases/latest/download/xurl-linux-amd64 \
  -o /usr/local/bin/xurl
chmod +x /usr/local/bin/xurl

# Authenticate
xurl auth login

# Test
xurl tweets post "Test post from agentika"
```

---

## Cost summary

| Tool | Monthly cost (typical) | Free tier limit |
|------|----------------------|-----------------|
| Hermes | $0 | Unlimited |
| Paperclip | $0 | Unlimited |
| n8n (self-hosted) | $0 | Unlimited |
| Brevo | $0 | 300 emails/day |
| Canva | $0–$15 | 5GB storage, basic designs |
| ComfyUI | $0 | GPU required |
| fal.ai | $0–$5 | $1 credit free |
| Higgsfield | $1–$10 | None (pay per use) |
| Suno | $0–$10 | Limited daily gens |
| ElevenLabs | $0–$5 | 10K chars/month |
| xurl/X API | $0 | 500 posts/month |

**Realistic monthly total for 1 active client:** $2–15  
**Realistic monthly total for 5 active clients:** $10–50
