# Example: E-commerce — Sustainable Fashion Brand

## Client profile

- **Business:** Tessuto Verde — sustainable clothing brand
- **Products:** Organic cotton t-shirts, €35–65 each; linen summer dresses, €80–120
- **Goal:** Increase online sales from 40 orders/month to 100 orders/month in 90 days
- **Budget:** €400/month content production
- **Current state:** Website with 800 monthly visitors, Instagram 1,200 followers, no TikTok

## Research findings (Research agent)

TikTok sustainability content is seeing 3–5x higher organic reach than Instagram for this product category. Competitors with 50K–200K TikTok followers are converting at 2–3x the industry average for e-commerce. The angle: showing production process and material sourcing — "slow fashion" narrative resonates strongly with the 18–35 demographic.

Instagram remains important for the 30–45 demographic who buy the higher-ticket items.

## Channel selection

| Channel | Primary audience | Content focus |
|---------|-----------------|---------------|
| TikTok | 18–35, sustainability-conscious | Process, sourcing, behind the scenes, try-ons |
| Instagram | 28–45 | Product photography, lifestyle, customer UGC |
| Email | Existing customers | Product launches, early access, loyalty |

## Content strategy

**TikTok — volume and velocity (5x/week)**
- Behind-the-scenes: fabric sourcing in Portugal, production process
- Day in the life: founder style content
- Product demonstrations: fabric quality, how it looks on different body types
- Social proof: customer unboxing reposts

**Instagram — quality and aspiration (4x/week)**
- Product photography (Canva-edited lifestyle shots)
- Customer testimonials (Visual Creator polished quote cards)
- Stories: daily polls, questions, product previews

**Email (2x/month)**
- New arrivals newsletter
- "Making of" story for new collections

## Visual Creator brief (example)

```
Client: Tessuto Verde
Platform: TikTok
Format: Short video (15–30s)
Concept: "How your t-shirt was made" — show the full journey from cotton field to finished garment
Footage: Client provides raw photos/videos of production
Tool:
  1. Assemble clips with ffmpeg
  2. Add Suno-generated ambient background music (specify: "calm, natural, organic sounds")
  3. ElevenLabs voiceover: founder's voice profile (Italian accent, warm)
Aspect ratio: 9:16, 1080×1920
Output: MP4, ≤90s
```

## TikTok + n8n publishing flow

```
Visual Creator → delivers video.mp4 to Paperclip
Strategist → approves + adds caption and hashtags brief to task
Copywriter → writes TikTok caption + 5 hashtags
Publisher → calls n8n MCP: run workflow "publish-tiktok"
  payload: { video_url: "...", caption: "...", privacy: "PUBLIC" }
n8n → TikTok Content Posting API → live
Publisher → logs TikTok video URL in Paperclip task
```

## Budget allocation

| Item | Month 1 | Month 2 | Month 3 |
|------|---------|---------|---------|
| Suno music tracks (5 tracks) | €0 (free tier) | €5 | €5 |
| ElevenLabs voiceovers | €0 (free tier) | €0 | €5 |
| fal.ai product image enhancements | €5 | €10 | €10 |
| Higgsfield clips (premium reels) | €0 | €20 | €20 |
| **Total** | **€5** | **€35** | **€40** |

## Revenue projection

| Month | Orders | Avg order value | Revenue | Content cost |
|-------|--------|----------------|---------|-------------|
| Baseline | 40 | €60 | €2,400 | €0 |
| Month 1 | 55 | €62 | €3,410 | €5 |
| Month 2 | 75 | €62 | €4,650 | €35 |
| Month 3 | 100 | €65 | €6,500 | €40 |

**ROAS month 3:** €6,500 revenue / €40 content spend = 162x

This is why we start organic: the leverage ratio is extraordinary when content quality and consistency are there.
