# n8n Workflow Templates

6 workflow JSON files ready to import into n8n.

## How to import

1. Open your n8n instance (https://n8n.crigamo3.com)
2. **Workflows** → **Add Workflow** → **Import from File** (or paste JSON)
3. Import each file in this directory
4. Set up credentials for each workflow (see below)
5. **Activate** each workflow (toggle top-right)

---

## Credentials to create in n8n

Go to **Settings → Credentials → Add Credential** for each of these:

### 1. LinkedIn Bearer Token
- Type: **Header Auth**
- Name: `LinkedIn Bearer Token`
- Header name: `Authorization`
- Header value: `Bearer YOUR_LINKEDIN_ACCESS_TOKEN`

Get token:
- LinkedIn Developer Portal → Create App → Auth → OAuth 2.0 tools
- Required scopes: `w_member_social` (personal) or `w_organization_social` (company page)
- Generate an access token via OAuth 2.0 flow

### 2. Facebook Graph Token
- Type: **Header Auth**
- Name: `Facebook Graph Token`
- Header name: `Authorization`
- Header value: `Bearer YOUR_PAGE_ACCESS_TOKEN`

Get token:
- Meta Developers → Create App → Graph API Explorer
- Select your Instagram Business Account or Facebook Page
- Required permissions: `instagram_content_publish`, `pages_manage_posts`, `pages_read_engagement`
- Generate a long-lived page access token

*Used by: publish-instagram, publish-facebook*

### 3. TikTok Bearer Token
- Type: **Header Auth**
- Name: `TikTok Bearer Token`
- Header name: `Authorization`
- Header value: `Bearer YOUR_TIKTOK_ACCESS_TOKEN`

Get token:
- TikTok Developer Portal → Create App
- Required scope: `video.publish`
- Complete OAuth 2.0 flow to get access token

### 4. YouTube OAuth2
- Type: **OAuth2 (Generic)**
- Name: `YouTube OAuth2`
- Authorization URL: `https://accounts.google.com/o/oauth2/auth`
- Access Token URL: `https://oauth2.googleapis.com/token`
- Scope: `https://www.googleapis.com/auth/youtube.upload`

Get credentials:
- Google Cloud Console → Enable YouTube Data API v3
- Create OAuth 2.0 credentials (Desktop or Web app)
- Add your n8n callback URL as authorized redirect URI

### 5. Brevo API Key
- Type: **Header Auth**
- Name: `Brevo API Key`
- Header name: `api-key`
- Header value: `YOUR_BREVO_API_KEY`

Get key:
- Brevo → Settings → API Keys → Generate API Key

---

## Workflow specifications

### publish-linkedin
**POST** `/webhook/publish-linkedin`
```json
{
  "text": "Post content",
  "author_urn": "urn:li:organization:12345678",
  "image_url": "https://..." 
}
```
Note: `author_urn` can be a person (`urn:li:person:xxx`) or organization (`urn:li:organization:xxx`). Find your organization ID in the LinkedIn Company Admin panel URL.

---

### publish-instagram
**POST** `/webhook/publish-instagram`
```json
{
  "caption": "Caption with #hashtags",
  "image_url": "https://...",
  "ig_user_id": "17841400123456789",
  "media_type": "IMAGE"
}
```
For Reels: use `"media_type": "REELS"` and `"video_url"` instead of `"image_url"`.  
Find `ig_user_id`: Graph API Explorer → `GET /me/accounts` → look for the Instagram account linked to your page.

---

### publish-tiktok
**POST** `/webhook/publish-tiktok`
```json
{
  "title": "Video caption",
  "video_url": "https://...",
  "privacy_level": "PUBLIC_TO_EVERYONE"
}
```
`privacy_level` options: `PUBLIC_TO_EVERYONE` | `MUTUAL_FOLLOW_FRIENDS` | `SELF_ONLY`  
Note: TikTok pulls the video from the URL server-side. The video must be publicly accessible.

---

### publish-facebook
**POST** `/webhook/publish-facebook`
```json
{
  "message": "Post text",
  "page_id": "123456789",
  "image_url": "https://..."
}
```
If `image_url` is provided → photo post. Otherwise → text post.  
Find `page_id`: Facebook Page → About → Page ID.

---

### publish-youtube
**POST** `/webhook/publish-youtube`
```json
{
  "title": "Video title",
  "description": "Description",
  "video_url": "https://...",
  "tags": ["tag1", "tag2"],
  "category_id": "22",
  "privacy_status": "public"
}
```
The workflow downloads the video from `video_url` and uploads it. For large videos (>500MB), increase the n8n execution timeout in Settings.

Common `category_id` values:
- `1` = Film & Animation
- `10` = Music  
- `22` = People & Blogs
- `24` = Entertainment
- `25` = News & Politics
- `27` = Education
- `28` = Science & Technology

---

### send-newsletter
**POST** `/webhook/send-newsletter`
```json
{
  "subject": "Newsletter subject",
  "html_content": "<p>Body here</p>",
  "list_ids": [1],
  "sender_name": "Brand Name",
  "sender_email": "hello@brand.com",
  "scheduled_at": "2026-06-10T10:00:00+02:00"
}
```
Omit `scheduled_at` to send immediately.  
Find `list_ids`: Brevo → Contacts → Lists → list ID shown next to each list name.

---

## Testing a workflow

Use the test button in n8n (lightning bolt icon) to send a test request, or call the webhook directly:

```bash
curl -X POST https://n8n.crigamo3.com/webhook/publish-linkedin \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Test post from agentika",
    "author_urn": "urn:li:organization:YOUR_ORG_ID"
  }'
```

Expected response:
```json
{
  "success": true,
  "post_id": "urn:li:share:...",
  "post_url": "https://www.linkedin.com/feed/"
}
```

---

## Calling workflows from the Publisher agent

The Publisher uses the n8n MCP to trigger workflows by name. Make sure:
1. All 6 workflows are **active** in n8n
2. The n8n MCP server is running at the URL in your `.env`
3. The workflow names match exactly: `publish-linkedin`, `publish-instagram`, etc.
