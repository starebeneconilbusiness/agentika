# n8n Integration

n8n is the workflow automation backbone of agentika. It handles social media publishing, analytics collection, and platform API integrations.

## Why n8n

- Free self-hosted — no per-execution costs
- MCP server built in (n8n Cloud or self-hosted with MCP enabled)
- Pre-built nodes for all major social platforms
- Webhook-based triggers work well with Hermes skill calls

## Architecture

```
Hermes (Publisher agent)
  → n8n MCP call: "run workflow publish-instagram"
  → n8n workflow: receives content + media URL
  → n8n node: Instagram Graph API
  → returns: { success: true, post_url: "https://..." }
```

## MCP endpoint

If you're using the n8n MCP server:
```
URL: https://your-n8n-instance.com/mcp-server/http
Key: your_n8n_api_key
```

## Required workflows to create

### publish-linkedin
**Trigger:** Webhook (POST)  
**Input:** `{ "text": "...", "image_url": "...", "scheduled": false }`  
**Action:** LinkedIn Share API v2  
**Output:** `{ "success": true, "post_url": "..." }`

### publish-instagram
**Trigger:** Webhook (POST)  
**Input:** `{ "caption": "...", "image_url": "...", "media_type": "IMAGE|REEL" }`  
**Action:** Facebook Graph API (Instagram Business Account)  
**Output:** `{ "success": true, "post_url": "..." }`

### publish-tiktok
**Trigger:** Webhook (POST)  
**Input:** `{ "title": "...", "video_url": "...", "privacy": "PUBLIC" }`  
**Action:** TikTok Content Posting API  
**Output:** `{ "success": true, "video_id": "..." }`

### publish-facebook
**Trigger:** Webhook (POST)  
**Input:** `{ "message": "...", "image_url": "...", "page_id": "..." }`  
**Action:** Facebook Graph API Pages  
**Output:** `{ "success": true, "post_id": "..." }`

### publish-youtube
**Trigger:** Webhook (POST)  
**Input:** `{ "title": "...", "description": "...", "video_url": "...", "tags": [] }`  
**Action:** YouTube Data API v3  
**Output:** `{ "success": true, "video_url": "..." }`

### send-newsletter
**Trigger:** Webhook (POST)  
**Input:** `{ "subject": "...", "html": "...", "list_id": "...", "from_name": "..." }`  
**Action:** Brevo node or direct API  
**Output:** `{ "success": true, "campaign_id": "..." }`

### collect-analytics
**Trigger:** Cron (every Monday 08:00)  
**Input:** Client list  
**Action:** Pull metrics from each platform API  
**Output:** Metrics stored in a database or Google Sheet  

## Creating workflows

1. Open your n8n instance
2. Import workflow templates from `integrations/n8n/workflows/` (when available)
3. Or create manually using the nodes listed above
4. Set the webhook URL in your Hermes Publisher profile

## Connecting platform accounts

Each platform requires OAuth or API credentials in n8n:
- **LinkedIn:** OAuth 2.0 (LinkedIn app credentials)
- **Instagram:** Facebook Developer App (Instagram Basic Display API)
- **TikTok:** TikTok Developer App (Content Posting API)
- **Facebook:** Facebook Developer App (Pages API)
- **YouTube:** Google Developer Console (YouTube Data API v3)

Store credentials in n8n's credential store — never in workflow JSON.
