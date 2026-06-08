# Canva Integration

Canva is used for brand-consistent design templates — social post graphics, newsletter headers, presentation decks, and ad creatives.

## Why Canva

- Excellent free tier for basic design work
- MCP server available: `@mcp_factory/canva-mcp-server`
- Brand kit keeps fonts, colors, and logos consistent across all designs
- Templates can be created once and reused across campaigns

## Setup

### 1. Create a Canva account
Go to https://canva.com and create a free account.

### 2. Create a Developer App
Go to https://www.canva.com/developers/
- Create a new app
- Note your Client ID and Client Secret

### 3. Install the MCP server
```bash
npm install -g @mcp_factory/canva-mcp-server
```

### 4. Set env vars
```bash
echo 'CANVA_CLIENT_ID=your_client_id' >> ~/.hermes/profiles/visual-creator/.env
echo 'CANVA_CLIENT_SECRET=your_client_secret' >> ~/.hermes/profiles/visual-creator/.env
echo 'CANVA_CLIENT_ID=your_client_id' >> ~/.hermes/profiles/strategist/.env
echo 'CANVA_CLIENT_SECRET=your_client_secret' >> ~/.hermes/profiles/strategist/.env
```

## MCP configuration (profile config.yaml)

```yaml
mcp_servers:
  canva:
    command: canva-mcp-server
    env:
      CANVA_CLIENT_ID: "${CANVA_CLIENT_ID}"
      CANVA_CLIENT_SECRET: "${CANVA_CLIENT_SECRET}"
    enabled: true
```

## Per-client Brand Kit

For each new client:
1. Create a new Brand Kit in Canva with their colors, fonts, and logo
2. Create base templates for each platform format:
   - Instagram square (1080×1080)
   - Instagram portrait (1080×1350)
   - Instagram story / TikTok (1080×1920)
   - LinkedIn post (1200×628)
   - Email header (600px wide)
3. Save template IDs in the client's Paperclip project

## Free tier limits

The free tier covers most small client needs. Canva Pro ($15/month or ~$120/year) adds:
- Brand Kit with multiple brands
- Background remover
- Magic resize across formats
- More premium elements

For managing 3+ clients, Canva Pro is worth the investment.
