# Hoya Box: Agent Space

Welcome to the **Agent Space**, the modular brain of the Hoya Box ecosystem. This directory contains the autonomous agents, specialized skills, and operational rules that power your multi-agent development environment.

## Overview

The Agent Space is designed to be grafted onto any project (the "Host Organism"). It provides a high-fidelity interface for strategic planning, autonomous execution, and real-time telemetry.

**Dual Interface Support:**
- **Claude Code (Opus 4.6)**: Native Agent Teams for parallel multi-agent coordination
- **Google Gemini CLI**: TOML-based command orchestration (legacy)

## Quick Start: Claude Code with Opus 4.6

### Prerequisites
- Claude Code CLI installed
- Anthropic API key configured

### Enable Agent Teams
Agent Teams are enabled by default in `.claude/settings.json`. Verify with:
```bash
claude --model opus
```

### Spawn an Agent Team
```
Create an agent team to [your objective]:
- Teammate 1 (sonnet): Focus on implementation
- Teammate 2 (sonnet): Focus on testing
- Teammate 3 (haiku): Explore and gather context
```

### Available Subagents
| Agent | Model | Purpose |
|-------|-------|---------|
| `orchestrator` | opus | Central coordination, team spawning |
| `code-architect` | opus | System design, architecture |
| `code-reviewer` | sonnet | Quality, security, maintainability |
| `debugger` | sonnet | Root cause analysis, bug fixing |
| `researcher` | haiku | Fast codebase exploration |
| `psych-monitor` | opus | Hallucination detection |
| `tdd-specialist` | sonnet | Test-driven development |

### Effort Levels
Control thinking depth via `/model` command:
- `max`: Complex architecture (Opus 4.6 only)
- `high`: Default for complex reasoning
- `medium`: Routine development
- `low`: Fast responses

## System Dependencies

### Core Runtime
- **Claude Code CLI**: Primary interface (Opus 4.6 recommended)
- **Python 3.10+**: Required for utility scripts
- **Git**: Required for workspace management

### Optional Dependencies
- **Google Gemini CLI**: For TOML-based legacy commands
- **FFmpeg**: For media production skills
- **ImageMagick**: For advanced image manipulation

### Python Libraries (Office Automation)
```bash
pip install python-docx openpyxl python-pptx gspread
```

## Folder Structure

```
agent_space/
├── .claude/             # Claude Code configuration
│   ├── settings.json    # Team settings, permissions, model config
│   ├── agents/          # Claude Code subagent definitions
│   ├── skills/          # Preloaded context for agents
│   └── commands/        # Custom slash commands
├── agents/              # Gemini-style agent definitions (AGENT.md)
├── skills/              # Atomic capabilities (69 skills, 15 domains)
├── rules/               # Constitutional guidelines and standards
├── commands/            # TOML command definitions (Gemini CLI)
├── config/              # Credential templates
└── .gemini/             # Gemini CLI runtime
```

## Configuration

### Claude Code (`.claude/settings.json`)
Pre-configured for Opus 4.6 with Agent Teams enabled:
```json
{
  "model": "claude-opus-4-6",
  "effortLevel": "high",
  "env": {
    "CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS": "1"
  }
}
```

### Environment Variables (`.env`)
```env
# Anthropic Claude (Primary)
ANTHROPIC_API_KEY=your_anthropic_api_key_here

# Google Gemini (Legacy)
GEMINI_API_KEY=your_gemini_api_key_here
```

*Note: The `.env` file is gitignored to prevent accidental leaks.*

## Agent Team Patterns

### Parallel Implementation
```
Create an agent team to implement the authentication module:
- Teammate 1 (sonnet): Implement core auth logic with TDD
- Teammate 2 (sonnet): Build API endpoints
- Teammate 3 (sonnet): Create integration tests
```

### Multi-Perspective Review
```
Create an agent team to review PR #142:
- Teammate 1 (opus): Security implications
- Teammate 2 (sonnet): Performance impact
- Teammate 3 (sonnet): Test coverage
Synthesize findings into cohesive summary.
```

### Exploration & Research
```
Create an agent team to explore the payment processing codebase:
- Teammate 1 (haiku): Map the data flow
- Teammate 2 (haiku): Find all external API calls
- Teammate 3 (haiku): Identify error handling patterns
```

## Custom Commands

### Claude Code (`.claude/commands/`)
- `/orbital-lead` - Aerospace newsletter pipeline
- `/audit-skills` - Validate skill definitions
- `/sync-knowledge` - Knowledge distillation

### Gemini CLI (`commands/`)
- `agent-orchestrator.toml` - Main orchestrator
- `create-agent.toml` - Agent creation workflow
- `audit-skills.toml` - Skill validation

## Project: The Orbital Lead

Automated aerospace newsletter pipeline.

| Command | Schedule | Description |
|---------|----------|-------------|
| `/orbital-lead "scout"` | Thursday | Scrape ArXiv and space news |
| `/orbital-lead "write"` | Friday | Generate newsletter drafts |
| `/orbital-lead "growth"` | Saturday | Create social media content |
| `/orbital-lead "full-cycle"` | - | Execute entire pipeline |

## Getting Started

1. **Clone**: Graft agent_space into your project root
2. **Configure**: Copy `.env.example` to `.env` and add API keys
3. **Launch**: Run `claude` in the project directory
4. **Orchestrate**: Ask Claude to spawn an agent team for your task

---
*Hoya Box Agent Space v2.0 - Opus 4.6 Agent Teams Edition*
