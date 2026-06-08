# Contributing to agentika

Contributions are welcome. The project is built on a simple principle: **massima resa con la minima spesa** — maximum output, minimum spend. Contributions that align with this principle are prioritised.

## What we're looking for

### High-value contributions
- New SOUL.md / AGENTS.md templates for new agent roles (PR agent, Customer Success, etc.)
- n8n workflow JSON exports for additional platforms
- New skills for AI tools (new video generators, image tools, etc.)
- New example campaigns for different business types
- Improvements to the spending playbook based on real results
- Translations of core documentation

### Lower-priority contributions
- Abstract refactoring with no concrete benefit
- Adding tools that cost money when a free alternative exists
- Features that only work for large agencies (we focus on small teams)

## How to contribute

1. Fork the repository
2. Create a feature branch: `git checkout -b feat/your-feature-name`
3. Make your changes
4. Test that install.sh still works end-to-end
5. Submit a pull request with a clear description

## Contribution guidelines

### New agent profiles
- Must include a `SOUL.md` (Hermes profile) and an `AGENTS.md` (Paperclip import)
- Must specify all required env vars and tools
- Must follow the heartbeat procedure pattern
- Must include at least one lens

### New skills
- Python scripts must work with just `python3 skill.py --help`
- Must handle missing env vars gracefully (print JSON error, exit 1)
- Must support `--output` for all file-producing commands
- Follow the pattern in `skills/higgsfield/` or `skills/suno/`

### New examples
- Must follow the `examples/local-business/README.md` structure
- Must include realistic budget breakdowns
- Must show the Tier 0 → Tier 1 progression

### Documentation
- Keep it practical — show commands, not just concepts
- Include cost information for every tool you mention
- Don't recommend paid tools when a free alternative exists

## Testing your changes

```bash
# Verify the install script runs without errors (dry run)
bash -n setup/install.sh

# Verify Python skills work
python3 skills/higgsfield/scripts/higgsfield.py --help
python3 skills/suno/scripts/suno.py --help
python3 skills/onboarding/onboard.py --help
```

## Questions

Open an issue with the `question` label. We respond in English and Italian.
