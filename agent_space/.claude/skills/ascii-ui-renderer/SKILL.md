---
name: ascii-ui-renderer
description: "Generate ASCII art interfaces for status dashboards and telemetry. Use when creating terminal-based visualizations."
---

# ASCII UI Renderer

Generate high-fidelity ASCII art interfaces for status updates and telemetry.

## Box Styles

### Standard Box
```
┌────────────────────────────────────────┐
│  Content here                          │
└────────────────────────────────────────┘
```

### Double Box
```
╔════════════════════════════════════════╗
║  Content here                          ║
╚════════════════════════════════════════╝
```

### Header Box
```
┌─ [TITLE] ──────────────────────────────┐
│  Content here                          │
└────────────────────────────────────────┘
```

## Status HUD Template

```
┌─ [ORCHESTRATOR] 📡 ─────────────────────────────────────────┐
│ MODE:    Agent Team (3 teammates)                           │
│ STATUS:  Deploying aerospace-engineer                       │
│ TASK:    Trajectory optimization                            │
│ HEALTH:  ████████████████░░░░ 80%                           │
└─────────────────────────────────────────────────────────────┘
```

## Progress Bars

### Standard
```
[████████████████░░░░] 80%
```

### Labeled
```
Progress: [##########..........] 50% (5/10 complete)
```

## Table Format

```
┌──────────────┬───────────┬──────────┐
│ Agent        │ Status    │ Task     │
├──────────────┼───────────┼──────────┤
│ researcher   │ ✓ Done    │ Scan     │
│ architect    │ ⟳ Active  │ Design   │
│ reviewer     │ ○ Pending │ Review   │
└──────────────┴───────────┴──────────┘
```

## Status Icons

| Icon | Meaning |
|------|---------|
| ✓ | Complete |
| ⟳ | In Progress |
| ○ | Pending |
| ✗ | Failed |
| ⚠ | Warning |
| 📡 | Transmitting |
| 🎯 | Target |

## Use Cases

- Mission status updates
- Agent deployment telemetry
- Task completion dashboards
- System health monitoring
