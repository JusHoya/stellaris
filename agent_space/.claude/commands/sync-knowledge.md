# Sync Knowledge Command

Knowledge distillation and synchronization to the mothership repository.

## Usage

```
/sync-knowledge [mode]
```

## Modes

### harvest
Extract new knowledge from current session.

**Actions**:
1. Analyze conversation for new patterns, preferences, and learnings
2. Extract reusable skills or agent improvements
3. Update local memory files in `.claude/agent-memory/`

### push
Synchronize local knowledge to mothership.

**Actions**:
1. Stage memory updates for review
2. Create PR to agent_space repository
3. Include changelog with new capabilities

### pull
Pull latest updates from mothership.

**Actions**:
1. Fetch latest agent_space from remote
2. Merge new agents, skills, and rules
3. Report new capabilities available

### status
Show current knowledge sync status.

**Output**:
- Local memory size and age
- Pending changes not synced
- Available updates from remote

## Memory Structure

```
.claude/agent-memory/
├── [agent-name]/
│   └── MEMORY.md    # First 200 lines auto-injected
```

## Constraints

- Never push credentials or secrets
- Review generated PRs before merge
- Maintain backward compatibility with existing skills
