---
name: skill-creator
description: "Generate skill definitions following the Agent Skills specification. Use when packaging workflows into reusable skills."
---

# Skill Creator

Generate high-quality Agent Skills following the Agent Skills specification.

## When to Use

- User asks to "create a skill" or "make a skill"
- Package a workflow into reusable format
- Modify or improve existing skill structure

## Workflow

### 1. Analysis & Naming
- Identify core task the skill solves
- Keep scope focused (split if too broad)
- Use `kebab-case` naming

### 2. Scaffolding

```
skill-name/
├── SKILL.md          # Required
├── scripts/          # Optional: Python/Bash/JS
├── references/       # Optional: Docs, templates
└── assets/           # Optional: Static resources
```

### 3. SKILL.md Template

```markdown
---
name: skill-name-here
description: [VERB] [OBJECT] to [GOAL]. Use when [TRIGGER].
---

# [Skill Name]

## Purpose
[Brief goal explanation]

## When to Use
- Condition A
- Condition B

## Instructions
1. **Step One**: Do X
2. **Step Two**: Do Y

## Best Practices
- Convention 1
- Convention 2

## Examples
[Input/output examples]
```

## Frontmatter Rules

| Field | Requirement | Max Length |
|-------|-------------|------------|
| name | Match folder, kebab-case | 64 chars |
| description | Third person, keywords | 1024 chars |

## Validation Checklist

- [ ] Name matches directory
- [ ] Description enables agent discovery
- [ ] File paths are relative
- [ ] YAML frontmatter is valid
- [ ] Instructions are actionable
