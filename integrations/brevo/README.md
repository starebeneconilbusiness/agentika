# Brevo Integration

Brevo (formerly Sendinblue) is used for all email marketing in agentika.

## Why Brevo

- Free tier: 300 emails/day, unlimited contacts — enough for most small clients
- MCP server available: `@houtini/brevo-mcp`
- Python SDK for programmatic access: `brevo-python`
- Transactional email + marketing campaigns in one platform

## Setup

### 1. Create a Brevo account
Go to https://app.brevo.com and create a free account.

### 2. Get your API key
Settings → API Keys → Generate a new API key.

### 3. Install the MCP server
```bash
npm install -g @houtini/brevo-mcp
```

### 4. Set the env var
```bash
echo 'BREVO_API_KEY=your_key_here' >> ~/.hermes/profiles/publisher/.env
echo 'BREVO_API_KEY=your_key_here' >> ~/.hermes/profiles/copywriter/.env
```

## MCP configuration (profile config.yaml)

```yaml
mcp_servers:
  brevo:
    command: npx
    args:
      - "@houtini/brevo-mcp"
    env:
      BREVO_API_KEY: "${BREVO_API_KEY}"
    enabled: true
```

## Common Brevo MCP operations

```
# List contact lists
brevo.getContacts()

# Create email campaign
brevo.createEmailCampaign({
  name: "Weekly Newsletter - Client Name",
  subject: "Subject line here",
  sender: { name: "Brand Name", email: "hello@brand.com" },
  templateId: 1,
  scheduledAt: "2026-06-10T10:00:00Z"
})

# Send campaign
brevo.sendEmailCampaign({ campaignId: 123 })
```

## Per-client setup

Each client should have:
- A dedicated contact list (create in Brevo dashboard)
- A sender name and email configured
- A default template matching their brand

## Free tier limits

| Limit | Value |
|-------|-------|
| Emails/day | 300 |
| Monthly | 9,000 |
| Contacts | Unlimited |
| Lists | Unlimited |
| Templates | Unlimited |

For clients with larger lists or send volume, upgrade to Starter (€25/month).
