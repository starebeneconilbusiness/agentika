#!/usr/bin/env bash
# agentika install script
# Sets up all Hermes profiles and installs required tools.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROFILES_SRC="$SCRIPT_DIR/hermes-profiles"
HERMES_PROFILES="$HOME/.hermes/profiles"

echo "=== agentika setup ==="
echo ""

# ─── Detect package managers ──────────────────────────────────────────────────

check_cmd() {
  command -v "$1" &>/dev/null
}

if ! check_cmd hermes; then
  echo "ERROR: Hermes is not installed. Install it first:"
  echo "  https://github.com/NousResearch/hermes-agent"
  exit 1
fi

if ! check_cmd python3; then
  echo "ERROR: python3 is required."
  exit 1
fi

if ! check_cmd node; then
  echo "ERROR: Node.js is required. Install it from https://nodejs.org"
  exit 1
fi

# ─── Python dependencies ──────────────────────────────────────────────────────

echo "→ Installing Python packages..."
pip install --quiet httpx brevo-python elevenlabs fal-client

# ─── Node.js / npm packages ───────────────────────────────────────────────────

echo "→ Installing MCP servers (npm)..."
if ! npm install -g @houtini/brevo-mcp @mcp_factory/canva-mcp-server; then
  echo "  WARNING: npm install failed. Check your Node.js setup and network access."
  echo "  You can retry manually: npm install -g @houtini/brevo-mcp @mcp_factory/canva-mcp-server"
fi

# ─── System tools ─────────────────────────────────────────────────────────────

if ! check_cmd ffmpeg; then
  echo "→ ffmpeg not found. Install with:"
  echo "    Ubuntu/Debian: sudo apt install ffmpeg"
  echo "    macOS:         brew install ffmpeg"
fi

if ! check_cmd xurl; then
  echo "→ xurl not found. Install from:"
  echo "    https://github.com/xdevplatform/xurl/releases"
fi

# ─── Hermes profiles ──────────────────────────────────────────────────────────

echo "→ Creating Hermes profiles..."

PROFILES=(
  "operator"
  "coder"
  "qa"
  "devops"
  "research"
  "copywriter"
  "publisher"
  "visual-creator"
  "strategist"
  "work-hunter"
)

for profile in "${PROFILES[@]}"; do
  dest="$HERMES_PROFILES/$profile"
  src="$PROFILES_SRC/$profile"

  mkdir -p "$dest/skills"

  if [[ -f "$src/SOUL.md" ]]; then
    cp "$src/SOUL.md" "$dest/SOUL.md"
    echo "  ✓ $profile SOUL.md"
  fi

  if [[ -f "$src/config.yaml" ]]; then
    cp "$src/config.yaml" "$dest/config.yaml"
    echo "  ✓ $profile config.yaml"
  fi

  if [[ ! -f "$dest/.env" ]]; then
    touch "$dest/.env"
  fi
done

# ─── Copy skills ──────────────────────────────────────────────────────────────

echo "→ Installing skills..."

SKILLS_SRC="$SCRIPT_DIR/../skills"

copy_skill() {
  local skill_name="$1"
  local dest_profile="$2"
  local dest="$HERMES_PROFILES/$dest_profile/skills/$skill_name"

  if [[ -d "$SKILLS_SRC/$skill_name" ]]; then
    cp -r "$SKILLS_SRC/$skill_name" "$dest"
    echo "  ✓ $skill_name → $dest_profile"
  fi
}

copy_skill "higgsfield" "visual-creator"
copy_skill "suno" "visual-creator"
copy_skill "onboarding" "operator"

# ─── Env file ─────────────────────────────────────────────────────────────────

if [[ ! -f "$SCRIPT_DIR/.env" ]]; then
  cp "$SCRIPT_DIR/.env.example" "$SCRIPT_DIR/.env"
  echo ""
  echo "→ Created setup/.env from .env.example"
  echo "  Fill in your API keys before running apply-env.sh"
fi

echo ""
echo "=== Setup complete ==="
echo ""
echo "Next steps:"
echo "  1. Edit setup/.env with your API keys"
echo "  2. Run: ./setup/apply-env.sh"
echo "  3. Start Hermes: hermes"
echo "  4. In Hermes: 'Onboard a new client'"
