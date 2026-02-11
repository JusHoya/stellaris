# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

Hoya Box: Agent Space is a modular multi-agent development environment designed to be grafted onto project repositories as an autonomous "brain." It supports dual orchestration:
- **Claude Code with Opus 4.6 Agent Teams** - Primary interface for Claude Code users
- **Google Gemini CLI** - Legacy TOML-based command framework

## Opus 4.6 Agent Teams Integration

This repository is configured for Claude Opus 4.6 with native Agent Teams support. Agent Teams enable parallel multi-agent coordination with shared task management and inter-agent communication.

### Activation

Agent Teams are enabled via `.claude/settings.json`. To spawn a team:

```
Create an agent team to [objective]. Spawn teammates for:
- [Role 1]: Focus on [specific domain]
- [Role 2]: Focus on [specific domain]
- [Role 3]: Validate and cross-check work
```

### Effort Levels (Opus 4.6)

Control thinking depth via settings or `/model` command:

| Level | Use Case |
|-------|----------|
| `max` | Complex architecture, critical decisions (Opus 4.6 only) |
| `high` | Complex reasoning when needed |
| `medium` | Routine development tasks |
| `low` | Simple queries, fast responses |

## Available Subagents

All subagents are defined in `.claude/agents/`:

### Core Orchestration (Skippy the Magnificent)
| Agent | Model | Purpose |
|-------|-------|---------|
| `orchestrator` | **opus** | Skippy - Central coordinator, spawns teams, validates completion |
| `agent-creator` | sonnet | Autonomously creates new agents and skills |
| `skill-auditor` | sonnet | Enforces quality standards across skills |
| `memory-manager` | haiku | Knowledge distillation and context sync |

### Engineering
| Agent | Model | Purpose |
|-------|-------|---------|
| `aerospace-engineer` | sonnet | GN&C, propulsion, structures, orbital mechanics |
| `code-architect` | sonnet | System design, architecture decisions |
| `code-reviewer` | haiku | Quality, security, maintainability reviews |
| `debugger` | sonnet | Root cause analysis, bug fixing |
| `tdd-specialist` | sonnet | Test-driven development |
| `reverse-engineer` | sonnet | Code analysis and porting |
| `optimization-specialist` | sonnet | Numerical optimization |
| `simulation-specialist` | sonnet | Monte Carlo and statistical analysis |

### Science & Research
| Agent | Model | Purpose |
|-------|-------|---------|
| `fusion-physicist` | sonnet | Plasma physics, reactor design, MHD |
| `researcher` | haiku | Fast codebase exploration |
| `research-specialist` | haiku | Deep web research and synthesis |
| `psych-monitor` | sonnet | Hallucination detection, output validation |

### Content & Marketing
| Agent | Model | Purpose |
|-------|-------|---------|
| `technical-writer` | haiku | Papers, PRDs, READMEs, documentation |
| `growth-hacker` | haiku | Viral content, engagement optimization |
| `social-media-engineer` | haiku | Platform-specific posting, trend analysis |
| `media-producer` | haiku | Scripts, video editing, thumbnails |

### Business & Operations
| Agent | Model | Purpose |
|-------|-------|---------|
| `financial-strategist` | sonnet | Market analysis, algo trading, portfolio management |
| `office-automation` | haiku | Word, Excel, PowerPoint, Google Suite |
| `cli-devops` | haiku | Git operations, workspace management |

## Available Skills

All skills are flat in `.claude/skills/<skill-name>/SKILL.md`:

### Aerospace
- `gnc-knowledge-base` - GNC terminology, coordinate systems
- `orbital-mechanics` - Trajectory design, Lambert solvers
- `propulsion-systems` - Engines, Isp, nozzle design
- `control-theory` - PID, LQR, Kalman filtering
- `spacecraft-dynamics` - 6-DOF simulation

### Coding
- `skill-creator` - Generate new skill definitions
- `agent-scaffolder` - Create agent configurations
- `tdd-methodologist` - Test-driven development patterns

### Finance
- `market-analysis` - Economic indicators, technical analysis
- `algo-trading` - Strategy design, backtesting

### Physics
- `plasma-physics` - MHD, stability, confinement
- `fusion-reactor-design` - Tokamak/stellarator sizing

### Research
- `web-researcher` - Deep internet research
- `arxiv-parser` - Scientific paper analysis

### Marketing
- `content-strategy` - Campaign planning, funnels
- `content-engine` - Threads, posts, newsletters
- `text-humanizer` - Remove AI artifacts

### Visualization
- `ascii-ui-renderer` - Status HUDs, telemetry displays
- `plot-generator` - Matplotlib charts

### DevOps
- `git-control` - Git workflows, branching
- `knowledge-distiller` - Sync to mothership

### Media
- `script-generator` - Video scripts
- `video-editor` - FFmpeg, MoviePy

### Office
- `ms-office-manipulator` - python-docx, openpyxl, python-pptx
- `google-suite-connector` - gspread, Google APIs

### Scientific
- `simulation-engine` - Monte Carlo, statistics
- `optimizer-toolbox` - SciPy, evolutionary algorithms

### Formatting
- `scientific-writing` - LaTeX, academic papers
- `readme-generator` - PRDs, documentation

## Key Rules

### 9-Step Reasoning Framework (from rules/rules.md)

1. **Dependency Analysis** - Verify tools exist; create via `agent-creator` if missing
2. **Risk Assessment** - Reading is "Low Risk"; Writing/Deleting is "High Risk"
3. **Abductive Reasoning** - Diagnose root cause on failure, don't blindly retry
4. **Information Availability** - Always read `AGENT.md` or `SKILL.md` before using a tool
5. **Precision** - Reference specific file paths and line numbers
6. **Completeness** - Plan → Execute → Verify → Report
7. **Response Inhibition** - Do not declare success until verification is complete

### Code Quality Standards

- No placeholder implementations (`pass # TODO`)
- No lazy copying (`// ... rest of code`)
- Comments explain WHY, not WHAT
- Verify external libraries exist before importing
- If same error occurs twice, STOP and re-evaluate
- All critical logic validated by `psych-monitor` before presenting to user

### Git Workflow

- Default merge target is the **current working branch**, not `main`
- Always verify current branch with `git branch --show-current` before merging

## Custom Commands

Slash commands in `.claude/commands/`:
- `/orbital-lead` - Aerospace newsletter pipeline
- `/audit-skills` - Validate skill definitions
- `/sync-knowledge` - Knowledge distillation to mothership

## Host Organism Pattern

When Agent Space is grafted onto a project:

```
<PROJECT_ROOT>/
├── .claude/             # Claude Code configuration (committed)
├── .gemini/commands/    # Active TOML commands (Gemini)
├── agent_space/         # This brain module
├── config/              # Environment vars, secrets (gitignored)
├── src/                 # Application source code
├── tests/               # Unit and integration tests
└── README.md
```

## System Dependencies

- **Claude Code CLI**: Primary interface (Opus 4.6 recommended)
- **Python 3.10+**: Required for utility scripts
- **Git**: Required for workspace management
- **FFmpeg**: Required for media production skills
- **Python libraries**: python-docx, openpyxl, python-pptx, gspread (office automation)

## Environment Variables

Key variables for full capability:
```bash
CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1  # Enable Agent Teams
CLAUDE_CODE_EFFORT_LEVEL=high           # Default effort level
ANTHROPIC_API_KEY=your-key              # API authentication
```
