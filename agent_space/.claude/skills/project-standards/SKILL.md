---
name: project-standards
description: "Enforce Hoya Box host organism architecture standards. Use when setting up or validating project structure."
---

# Project Standards Skill

Standards for the Hoya Box "Host Organism" architecture pattern.

## Canonical Folder Structure

```
<PROJECT_ROOT>/
├── .claude/               # Claude Code configuration (committed)
│   ├── settings.json      # Team settings, permissions
│   ├── agents/            # Subagent definitions
│   ├── skills/            # Preloaded context
│   └── commands/          # Custom slash commands
├── .gemini/               # Gemini CLI runtime
│   ├── commands/          # Active TOML commands
│   └── tmp/               # Temporary scratchpad (gitignored)
├── agent_space/           # The Brain module
│   ├── agents/            # Gemini agent definitions
│   ├── skills/            # Atomic capabilities
│   └── rules/             # Constitution & Memory
├── config/                # Environment vars, secrets (gitignored)
├── docs/                  # Architecture decision records, API docs
├── scripts/               # Setup, build, deployment scripts
├── src/                   # Source code
├── tests/                 # Unit and integration tests
├── .gitignore             # Must exclude secrets and tmp
└── README.md              # Entry point for humans
```

## Guardrails

### Protected Zones
- `agent_space/`: Do not modify unless tasked with "Self-Improvement"
- `.gemini/commands/`: Only `cli-workspace-manager` writes here

### Path Resolution
- Always use relative paths from `<PROJECT_ROOT>`
- Assume `agent_space` is at root level unless configured otherwise

### Code Quality
- No code without tests
- No hardcoded credentials in `src/`
- TDD preferred for critical logic

### Git Hygiene
- Merge into current branch by default (not `main`)
- Verify branch with `git branch --show-current` before merge
