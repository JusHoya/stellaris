---
name: strategic-planning
description: "Plan complex multi-step tasks with phased execution. Use when decomposing large objectives into actionable steps."
---

# Strategic Planning Skill

Methodology for planning complex multi-step tasks before execution.

## Planning Template

```markdown
# Implementation Plan

## Objective
[Clear statement of what we're building/changing]

## Scope
- In scope: [What's included]
- Out of scope: [What's explicitly excluded]

## Architecture
[High-level design or changes to existing architecture]

## Agent Roster
| Agent | Role | Tasks |
|-------|------|-------|
| [agent-name] | [role] | [assigned tasks] |

## Phases

### Phase 1: [Name]
- [ ] Task 1
- [ ] Task 2

### Phase 2: [Name]
- [ ] Task 3
- [ ] Task 4

## Data Flow
[Mermaid diagram or text description of how data/control flows]

## Risks & Mitigations
| Risk | Mitigation |
|------|------------|
| [potential issue] | [how we'll handle it] |

## Approval Request
Please confirm to proceed with this plan.
```

## Planning Principles

1. **Decompose**: Break complex tasks into atomic, verifiable steps
2. **Sequence**: Order tasks by dependencies
3. **Parallelize**: Identify independent tasks for agent teams
4. **Validate**: Include verification steps for each phase
5. **Rollback**: Plan for failure recovery

## Effort Estimation

Do NOT include time estimates. Focus on:
- Number of files affected
- Complexity (low/medium/high)
- Risk level
- Dependencies on external factors
