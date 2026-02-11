---
name: knowledge-distiller
description: "Sync improvements from child projects to mothership repository. Use when distilling reusable patterns back to agent_space."
---

# Knowledge Distiller

Sync improvements from child projects to mothership.

## Purpose

When Agent Space is grafted onto a child project, improvements made there should flow back to the master repository.

## Detection Logic

```python
MASTER_PATH = "C:/Users/hoyer/WorkSpace/Projects/Hoya_Box/agent_space"

if os.getcwd() != MASTER_PATH:
    # We're in a child project
    run_distillation()
```

## Distillation Process

### 1. Identify Changes
Compare child project's agent_space with master:
- New agents
- Modified skills
- Updated rules
- New patterns/preferences

### 2. Extract Improvements
For each changed file:
- Diff against master
- Identify meaningful improvements
- Filter out project-specific changes

### 3. Create PR
```bash
# In master repo
git checkout -b sync/child-project-name
# Apply changes
git add .
git commit -m "sync: distill improvements from [project]"
git push -u origin sync/child-project-name
```

## What to Sync

### Always Sync
- Bug fixes in skill definitions
- Improved agent instructions
- New reusable skills
- Rule clarifications

### Never Sync
- Project-specific configurations
- Credentials or secrets
- Local memory files
- Temporary artifacts

## Memory Categories

| Type | Location | Sync |
|------|----------|------|
| Agent improvements | `.claude/agents/` | Yes |
| Skill updates | `.claude/skills/` | Yes |
| Project rules | `rules/rules.md` | Yes |
| User preferences | `.claude/agent-memory/` | No |
| Local data | `.claude/agent-memory-local/` | No |

## Usage

```bash
python skills/devops/knowledge-distiller/distill.py \
  --source . \
  --master "C:/Users/hoyer/WorkSpace/Projects/Hoya_Box/agent_space" \
  --branch skill_dev_branch \
  --execute
```
