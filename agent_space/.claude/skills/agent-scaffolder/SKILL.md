---
name: agent-scaffolder
description: "Scaffold agent directories and configurations for Claude Code and Gemini CLI. Use when creating new agents."
---

# Agent Scaffolder

Construct agent directories and configurations.

## Purpose

Create complete agent definitions for both Claude Code and Gemini CLI formats.

## Claude Code Agent Template

Location: `.claude/agents/[name].md`

```markdown
---
name: [kebab-case-name]
description: [When to use - keywords for discovery]
tools: [List of allowed tools]
model: [opus|sonnet|haiku]
permissionMode: [default|acceptEdits|plan]
maxTurns: [number]
skills:
  - [skill-1]
  - [skill-2]
memory: [user|project|local]
---

# [Agent Name]

## Role
[Role definition]

## Capabilities
[What this agent can do]

## Workflow
[Step by step process]

## Constraints
[Limitations and rules]
```

## Gemini CLI Agent Template

Location: `agents/[name]/AGENT.md`

```markdown
---
name: [agent-name]
model: [gemini-model]
role: [role title]
version: 1.0.0
---

# [Agent Name]

## Mission
[Purpose and goals]

## Capabilities (Skills)
- **[skill-name](path/to/SKILL.md)**
  - *Usage:* "When to use"

## Operational Workflow
[Step by step process]

## Personality
[Voice and style]
```

## Validation

- [ ] Name follows kebab-case
- [ ] Description enables discovery
- [ ] Skills exist and are referenced correctly
- [ ] Model appropriate for complexity
