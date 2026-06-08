#!/usr/bin/env bash
# Reads setup/.env and writes the relevant variables to each Hermes profile's .env file.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_FILE="$SCRIPT_DIR/.env"
HERMES_PROFILES="$HOME/.hermes/profiles"

if [[ ! -f "$ENV_FILE" ]]; then
  echo "ERROR: setup/.env not found. Run install.sh first."
  exit 1
fi

# Source the env file
set -a
source "$ENV_FILE"
set +a

write_env() {
  local profile="$1"
  local dest="$HERMES_PROFILES/$profile/.env"
  shift
  local vars=("$@")

  mkdir -p "$HERMES_PROFILES/$profile"
  > "$dest"

  for var in "${vars[@]}"; do
    value="${!var:-}"
    if [[ -n "$value" ]]; then
      echo "${var}=${value}" >> "$dest"
    fi
  done

  echo "  ✓ $profile/.env"
}

echo "→ Applying env vars to Hermes profiles..."

# Operator (master profile)
write_env "operator" \
  PAPERCLIP_API_KEY \
  PAPERCLIP_URL \
  MCP_N8N_MCP_API_URL \
  MCP_N8N_MCP_API_KEY \
  GITHUB_TOKEN

# Copywriter
write_env "copywriter" \
  BREVO_API_KEY \
  PAPERCLIP_API_KEY \
  PAPERCLIP_URL

# Publisher
write_env "publisher" \
  BREVO_API_KEY \
  MCP_N8N_MCP_API_URL \
  MCP_N8N_MCP_API_KEY \
  PAPERCLIP_API_KEY \
  PAPERCLIP_URL

# Visual Creator
write_env "visual-creator" \
  CANVA_CLIENT_ID \
  CANVA_CLIENT_SECRET \
  HIGGSFIELD_API_KEY \
  SUNO_API_KEY \
  FAL_KEY \
  ELEVENLABS_API_KEY \
  PAPERCLIP_API_KEY \
  PAPERCLIP_URL

# Strategist
write_env "strategist" \
  CANVA_CLIENT_ID \
  CANVA_CLIENT_SECRET \
  MCP_N8N_MCP_API_URL \
  MCP_N8N_MCP_API_KEY \
  PAPERCLIP_API_KEY \
  PAPERCLIP_URL

# Work Hunter
write_env "work-hunter" \
  MCP_N8N_MCP_API_URL \
  MCP_N8N_MCP_API_KEY \
  PAPERCLIP_API_KEY \
  PAPERCLIP_URL \
  GITHUB_TOKEN

# Tech profiles
for profile in coder qa devops research; do
  write_env "$profile" \
    PAPERCLIP_API_KEY \
    PAPERCLIP_URL \
    GITHUB_TOKEN
done

echo ""
echo "=== All profiles updated ==="
