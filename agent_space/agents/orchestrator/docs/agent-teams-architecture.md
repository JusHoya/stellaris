# Claude Code Agent Teams Architecture

Reverse-engineered from the Hoya Box Agent Space codebase (`skills_dev_branch`).

---

## 1. Activation & Configuration

### Settings (`/.claude/settings.json`)

| Key | Value | Purpose |
|-----|-------|---------|
| `env.CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS` | `"1"` | Feature flag enabling Agent Teams |
| `model` | `"claude-opus-4-6"` | Default model for the lead agent |
| `effortLevel` | `"low"` / `"medium"` / `"high"` / `"max"` | Thinking depth control |
| `teammateMode` | `"auto"` | Teammates can be auto-spawned |
| `permissions.allow` | Array of tool patterns | Whitelisted tools (supports glob: `Bash(git *)`, `Task(*)`) |
| `permissions.deny` | Array of tool patterns | Blacklisted tools |
| `hooks.TaskCompleted` | Array of hook objects | Shell commands triggered on task completion |
| `attribution.commit` | String | Appended to all git commit messages |

### Entry Point: `/team` Command (`/.claude/commands/team.md`)

Invoked as `/team <objective>`. The `$ARGUMENTS` placeholder is replaced with the user's text. This command bootstraps the full team lifecycle by invoking the orchestrator personality (Skippy).

---

## 2. Agent Definition Schema

Every agent is a markdown file in `/.claude/agents/<name>.md` with YAML frontmatter:

```yaml
---
name: kebab-case-name          # Unique identifier
description: "When to use..."  # Triggers agent selection
tools: Read, Glob, Grep, ...   # Comma-separated tool whitelist
model: opus | sonnet | haiku   # Model tier
permissionMode: default | acceptEdits | plan | delegate
maxTurns: 15-50                # Max conversation turns
skills:                        # Optional skill references
  - skill-name
memory: project | user | local # Memory scope (optional)
---
```

### Frontmatter Fields

| Field | Required | Description |
|-------|----------|-------------|
| `name` | Yes | Kebab-case identifier matching filename |
| `description` | Yes | Natural language description for agent routing |
| `tools` | Yes | Comma-separated list of allowed Claude Code tools |
| `model` | Yes | One of `opus`, `sonnet`, `haiku` |
| `permissionMode` | Yes | Controls what the agent can do without asking |
| `maxTurns` | Yes | Maximum conversation turns before forced stop |
| `skills` | No | List of skill names the agent can reference |
| `memory` | No | Memory persistence scope |

### Permission Modes

| Mode | Behavior |
|------|----------|
| `default` | All actions require user approval |
| `acceptEdits` | File edits auto-approved; destructive actions still gated |
| `plan` | Read-only analysis; no writes allowed |
| `delegate` | Can spawn sub-agents (orchestrator only, implied) |

---

## 3. Model Tier System

Strict three-tier model hierarchy enforced by convention:

| Tier | Model | Cost | Assigned To |
|------|-------|------|-------------|
| **Opus** | `claude-opus-4-6` | Highest | Team lead (orchestrator) ONLY |
| **Sonnet** | `claude-sonnet-4-5-*` | Medium | Agents requiring complex reasoning: `code-architect`, `debugger`, `aerospace-engineer`, `fusion-physicist`, `financial-strategist`, `psych-monitor`, `skill-auditor`, `tdd-specialist`, `simulation-specialist`, `optimization-specialist`, `reverse-engineer`, `agent-creator` |
| **Haiku** | `claude-haiku-4-5-*` | Lowest | Content, review, and utility agents: `technical-writer`, `code-reviewer`, `researcher`, `growth-hacker`, `social-media-engineer`, `media-producer`, `memory-manager`, `office-automation`, `cli-devops`, `research-specialist` |

---

## 4. Full Agent Roster (23 agents)

### Core Orchestration

| Agent | Model | permissionMode | maxTurns | Tools | Skills |
|-------|-------|----------------|----------|-------|--------|
| `orchestrator` | opus | default | 50 | Read, Glob, Grep, Bash, Edit, Write, Task, WebSearch, WebFetch, TodoWrite | strategic-planning, project-standards |
| `agent-creator` | sonnet | acceptEdits | 30 | Read, Glob, Grep, Edit, Write, Bash | skill-creator, agent-scaffolder |
| `skill-auditor` | sonnet | acceptEdits | 30 | Read, Glob, Grep, Edit, Write | skill-reviewer, skill-updater |
| `memory-manager` | haiku | acceptEdits | 25 | Read, Glob, Grep, Bash, Edit, Write | knowledge-distiller |
| `psych-monitor` | sonnet | plan | 15 | Read, Glob, Grep, WebSearch | (none) |

### Engineering

| Agent | Model | permissionMode | maxTurns | Tools |
|-------|-------|----------------|----------|-------|
| `code-architect` | sonnet | plan | 30 | Read, Glob, Grep, WebSearch, WebFetch |
| `code-reviewer` | haiku | plan | (default) | Read, Glob, Grep |
| `debugger` | sonnet | acceptEdits | (default) | Read, Glob, Grep, Bash, Edit, Write |
| `tdd-specialist` | sonnet | acceptEdits | (default) | Read, Glob, Grep, Bash, Edit, Write |
| `reverse-engineer` | sonnet | acceptEdits | 30 | Read, Glob, Grep, Bash, Edit, Write |
| `optimization-specialist` | sonnet | (default) | (default) | (varies) |
| `simulation-specialist` | sonnet | (default) | (default) | (varies) |
| `aerospace-engineer` | sonnet | (default) | (default) | (varies) |
| `fusion-physicist` | sonnet | (default) | (default) | (varies) |

### Research & Validation

| Agent | Model | permissionMode | maxTurns | Tools |
|-------|-------|----------------|----------|-------|
| `researcher` | haiku | plan | 15 | Read, Glob, Grep |
| `research-specialist` | haiku | plan | 25 | Read, Glob, Grep, WebSearch, WebFetch |

### Content & Marketing

| Agent | Model | permissionMode | maxTurns | Tools |
|-------|-------|----------------|----------|-------|
| `technical-writer` | haiku | acceptEdits | 30 | Read, Glob, Grep, Edit, Write, WebSearch |
| `growth-hacker` | haiku | (default) | (default) | (varies) |
| `social-media-engineer` | haiku | (default) | (default) | (varies) |
| `media-producer` | haiku | (default) | (default) | (varies) |

### Business & Operations

| Agent | Model | permissionMode | maxTurns | Tools |
|-------|-------|----------------|----------|-------|
| `financial-strategist` | sonnet | (default) | (default) | (varies) |
| `office-automation` | haiku | (default) | (default) | (varies) |
| `cli-devops` | haiku | acceptEdits | 25 | Read, Glob, Grep, Bash, Edit, Write |

---

## 5. Task Management System

Claude Code provides built-in task primitives used by Agent Teams:

### TaskCreate

Creates a new task visible to all team members.

**Inputs:**
- `subject` (string, required): Imperative title, e.g., "Fix auth bug"
- `description` (string, required): Detailed requirements and acceptance criteria
- `activeForm` (string, optional): Present continuous form for spinner display, e.g., "Fixing auth bug"

**Output:** Task object with auto-generated `id`, status `pending`, no owner.

### TaskUpdate

Modifies an existing task.

**Inputs:**
- `taskId` (string, required): Task ID
- `status`: `pending` | `in_progress` | `completed` | `deleted`
- `subject`, `description`, `activeForm`: Override text fields
- `owner` (string): Agent name to assign the task
- `addBlocks` (string[]): Task IDs that cannot start until this completes
- `addBlockedBy` (string[]): Task IDs that must complete before this starts
- `metadata` (object): Arbitrary key-value pairs

**Status Workflow:** `pending` -> `in_progress` -> `completed` (or `deleted`)

### TaskList

Returns summary of all tasks: `id`, `subject`, `status`, `owner`, `blockedBy`.

### TaskGet

Returns full task details by ID including `blocks`, `blockedBy`, `description`.

### Task Dependencies

Dependencies are directional:
- `addBlockedBy`: "I cannot start until task X finishes"
- `addBlocks`: "Task X cannot start until I finish"

Blocked tasks have non-empty `blockedBy` lists. Teammates should check `blockedBy` before claiming work.

---

## 6. Teammate Spawning

Teammates are spawned using the **Task tool** with `team_name` parameter:

### Task Tool (for spawning)

**Inputs:**
- `team_name`: Name of the team (from TeamCreate)
- `name`: Descriptive agent name
- `subagent_type`: Agent type from `/.claude/agents/` (e.g., `code-architect`)
- `model`: `sonnet` or `haiku` (never `opus` for teammates)
- `prompt`: Focused instructions with objectives, deliverables, and context

The `subagent_type` maps to the agent markdown file which provides:
- System prompt (the markdown body)
- Tool whitelist
- Permission mode
- Skill references
- Memory scope

### TeamCreate

Initializes a named team. All subsequent `Task` calls with matching `team_name` join this team.

### TeamDelete

Cleans up team resources after mission complete.

---

## 7. Inter-Agent Communication (SendMessage)

### Message Types

| Type | Target | Purpose |
|------|--------|---------|
| `message` | Single agent (by name) | Direct message to specific teammate |
| `broadcast` | All teammates | Team-wide announcement (expensive, use sparingly) |
| `shutdown_request` | Single agent | Ask teammate to gracefully exit |
| `shutdown_response` | Requester | Approve (`approve: true`) or reject shutdown with reason |
| `plan_approval_request` | (auto-sent) | When agent with `plan_mode_required` calls ExitPlanMode |
| `plan_approval_response` | Single agent | Approve or reject a teammate's plan |

### SendMessage Schema

```json
{
  "type": "message" | "broadcast" | "shutdown_request" | "shutdown_response" | "plan_approval_response",
  "recipient": "agent-name",       // Required for message, shutdown_request, plan_approval_response
  "content": "message text",       // Required for message, broadcast
  "summary": "5-10 word preview",  // Required for message, broadcast
  "request_id": "abc-123",         // Required for shutdown_response, plan_approval_response
  "approve": true | false          // Required for shutdown_response, plan_approval_response
}
```

### Communication Rules

- Agent text output is NOT visible to teammates; must use SendMessage
- Messages are auto-delivered (no inbox polling needed)
- Refer to teammates by NAME, never by UUID
- Broadcast sends N separate messages (one per teammate) -- costly

---

## 8. Status Broadcasting Protocol

The orchestrator (Skippy) maintains console presence using a structured format:

### Deployment Phase
```
[SKIPPY] Spinning up the team. Try to keep up, monkeys.
[SKIPPY] >>> Deploying: {agent-name} (model: {model}) - "{task description}"
[SKIPPY] {N} agents deployed. The Magnificent Skippy is coordinating.
```

### Status Updates (periodic)
```
[SKIPPY] [STATUS] Team Activity:
  - {agent}: WORKING - "{current task summary}"
  - {agent}: WAITING - Blocked on {dependency}
  - {agent}: IDLE - Available for assignment
```

### Task Completion
```
[SKIPPY] [DONE] {agent} completed: "{task summary}"
[SKIPPY] [QUEUE] Assigning {next-task} to {agent}
```

### Phase Transitions
```
[SKIPPY] ========================================
[SKIPPY] PHASE {N} COMPLETE: {phase name}
[SKIPPY] Results: {brief summary}
[SKIPPY] Moving to PHASE {N+1}: {next phase name}
[SKIPPY] ========================================
```

### Progress Reports
```
[SKIPPY] [PROGRESS] {completed}/{total} tasks complete
  Active: {list of working agents}
  Waiting: {list of blocked agents}
  ETA: Faster than any monkey could do it
```

### Mission Complete
```
[SKIPPY] ========================================
[SKIPPY] MISSION COMPLETE
[SKIPPY] Tasks: {completed}/{total}
[SKIPPY] Team: Disbanded (they served their purpose)
[SKIPPY] ========================================
[SKIPPY] You're welcome. Now where's my juice box?
```

---

## 9. Complete Lifecycle (7 Steps)

### Step 1: Analyze Objective
- Parse user intent
- Identify required domains (coding, research, content, science)
- Determine minimum viable team size
- Check for agent/skill gaps (create via `agent-creator` if missing)

### Step 2: Draft Plan & Get Approval
- Present deployment plan: team roster, task breakdown, dependencies, cost profile
- **BLOCK until user approves** (non-negotiable gate)

### Step 3: Create Team & Tasks
1. `TeamCreate` with descriptive name
2. `TaskCreate` for each task
3. `TaskUpdate` with `addBlockedBy` to set dependency chains

### Step 4: Deploy Teammates
- Spawn via `Task` tool with `team_name`, `subagent_type`, `model`, `prompt`
- Broadcast `[SKIPPY] >>> Deploying:` for each agent
- Enforce model tier rules strictly

### Step 5: Assign Tasks & Monitor
1. `TaskUpdate` to set `owner` on each task
2. Teammates pick up tasks: check `TaskList` -> find `pending` with no `blockedBy` -> claim with `TaskUpdate(owner=self)`
3. Orchestrator sends periodic `[STATUS]` broadcasts
4. On completion: `[DONE]` + assign next task from queue

### Step 6: Validate & Synthesize
1. All tasks complete -> spawn `psych-monitor` (sonnet tier) to validate outputs
2. Psych-monitor checks: file references exist, imports are real, APIs match docs, code matches claims
3. Synthesize validated outputs into cohesive report

### Step 7: Shutdown & Cleanup
1. `SendMessage(type: "shutdown_request")` to each teammate
2. Wait for `shutdown_response(approve: true)` from each
3. `TeamDelete` to clean up resources
4. Final `[SKIPPY] MISSION COMPLETE` broadcast

---

## 10. Hooks System

Settings support event-driven hooks:

```json
"hooks": {
  "TaskCompleted": [{
    "hooks": [{
      "type": "command",
      "command": "echo '[TASK COMPLETE] Validating output...'"
    }]
  }]
}
```

Currently configured: `TaskCompleted` fires a shell echo. This is extensible for validation scripts, notifications, or CI triggers.

---

## 11. Skills System

Skills are referenced by agents and loaded as additional context.

### Structure
```
/.claude/skills/<domain>/<skill-name>/SKILL.md
```

### SKILL.md Format
```yaml
---
name: skill-name
description: "When to use this skill"
---

# Skill Title

[Instructional content, templates, examples]
```

Skills are NOT executable code. They are prompt-injected context that shapes agent behavior. An agent listing `skills: [strategic-planning]` gets the content of that SKILL.md appended to its system prompt.

---

## 12. Orchestrator Reasoning Framework

The orchestrator follows a 6-step loop for every request:

1. **Analyze**: Parse intent, scan available agents and skills
2. **Plan**: Draft implementation plan with agents, skills, tasks, data flow
3. **Approve**: Present plan, WAIT for user confirmation
4. **Execute**: Phase-by-phase execution with live status updates
5. **Validate**: Use `psych-monitor` to validate all outputs
6. **Report**: Present final report

This maps to the project-wide 9-Step Reasoning Framework from `rules/rules.md`:
1. Dependency Analysis
2. Risk Assessment
3. Abductive Reasoning (diagnose on failure)
4. Information Availability (read before use)
5. Precision (specific paths/lines)
6. Completeness (Plan -> Execute -> Verify -> Report)
7. Response Inhibition (no premature success)

---

## 13. Behavioral Contracts

### Orchestrator Guarantees
- Never skips planning for complex tasks
- Never proceeds without user approval
- Never lets console go silent during team operations
- Validates all outputs before presenting to user
- Leaves system in buildable state after each change

### Teammate Guarantees
- Respects tool whitelist from agent definition
- Respects permission mode constraints
- Marks tasks `in_progress` before starting work
- Marks tasks `completed` only when fully done (not partial)
- Responds to `shutdown_request` with `shutdown_response`
- Communicates via `SendMessage` (text output is invisible to team)

### Task Ownership Protocol
- Tasks start as `pending` with no owner
- Teammates claim tasks via `TaskUpdate(owner=self)`
- Prefer lowest-ID tasks first (earlier tasks set up context)
- Check `blockedBy` is empty before claiming
- After completing, call `TaskList` to find next available work

---

## Summary: Tool → Action Mapping

| Claude Tool | Agent Teams Action |
|-------------|-------------------|
| `TeamCreate` | Initialize named team |
| `TeamDelete` | Clean up team resources |
| `Task` (with `team_name`) | Spawn teammate with agent type and model |
| `TaskCreate` | Create task with subject, description |
| `TaskUpdate` | Set status, owner, dependencies |
| `TaskList` | List all tasks with status |
| `TaskGet` | Get full task details by ID |
| `SendMessage(message)` | DM a specific teammate |
| `SendMessage(broadcast)` | Message all teammates |
| `SendMessage(shutdown_request)` | Request teammate exit |
| `SendMessage(shutdown_response)` | Approve/reject shutdown |
| `SendMessage(plan_approval_response)` | Approve/reject plan |
