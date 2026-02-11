# Gemini CLI Team Coordination Architecture

**Date:** 2026-02-07
**Status:** Design Proposal
**Author:** code-architect

---

## 1. Architecture Overview

Gemini CLI cannot run sub-agents in parallel (Issue #17749, 0/4 complete). The coordination architecture therefore uses **sequential sub-agent delegation with orchestrator-managed state**.

```
User -> /team [objective]
         |
         v
  [Skippy Orchestrator] (gemini-2.5-pro, main context)
         |
         |-- delegates to --> sub-agent A (independent context)
         |                        |
         |   <-- result ----------+
         |
         |-- delegates to --> sub-agent B (independent context)
         |                        |
         |   <-- result ----------+
         |
         v
  [Skippy synthesizes results, broadcasts status]
```

**Core pattern:** The orchestrator maintains a markdown task checklist in its own context. It delegates each task to the appropriate sub-agent one at a time, collects the result, updates the checklist, broadcasts status, then moves to the next task. This is the "relay race" pattern -- sequential handoffs with centralized state.

**What is preserved from Claude Agent Teams:**
- Skippy personality and [SKIPPY] telemetry format
- 7-step lifecycle (Analyze, Plan, Approve, Execute, Monitor, Validate, Shutdown)
- Per-agent model selection
- Independent context windows per sub-agent
- Agent definition parity (same names, same specializations)

**What degrades gracefully:**
- Parallel execution becomes sequential (status broadcast between each)
- Shared task list becomes orchestrator-managed checklist (in-context)
- Inter-agent messaging becomes orchestrator relay
- Shutdown protocol becomes simple completion (sub-agents auto-terminate)

---

## 2. Sub-Agent Definitions

Sub-agents go in `.gemini/agents/*.md` with this frontmatter schema:

```yaml
---
name: agent-name
description: "When to delegate to this agent"
kind: agent
tools:
  - shell
  - file_read
  - file_write
  - web_search
model: gemini-2.5-pro
temperature: 0.2
max_turns: 30
timeout_mins: 10
---

# System Prompt

[Agent-specific instructions, personality, constraints]
```

### Model Tier Mapping

| Claude Tier | Claude Model | Gemini Model | Rationale |
|-------------|-------------|--------------|-----------|
| Opus (lead only) | claude-opus-4-6 | gemini-2.5-pro | Orchestrator only |
| Sonnet (reasoning) | claude-sonnet-4-5 | gemini-2.5-pro | Complex reasoning agents |
| Haiku (utility) | claude-haiku-4-5 | gemini-2.5-flash | Content, utility, exploration |

Note: gemini-3-pro-preview and gemini-3-flash-preview can be substituted when they exit preview.

### Full Agent Roster

| Claude Agent | Gemini Sub-Agent | Gemini Model | Tools | max_turns | timeout_mins |
|-------------|-----------------|--------------|-------|-----------|-------------|
| **Core Orchestration** |
| orchestrator | N/A (is the lead) | gemini-2.5-pro | -- | -- | -- |
| agent-creator | agent-creator | gemini-2.5-pro | shell, file_read, file_write | 30 | 10 |
| skill-auditor | skill-auditor | gemini-2.5-pro | file_read, file_write | 25 | 8 |
| memory-manager | memory-manager | gemini-2.5-flash | file_read, file_write, shell | 20 | 5 |
| psych-monitor | psych-monitor | gemini-2.5-pro | file_read, web_search | 15 | 5 |
| **Engineering** |
| code-architect | code-architect | gemini-2.5-pro | file_read, web_search | 30 | 10 |
| code-reviewer | code-reviewer | gemini-2.5-flash | file_read | 20 | 5 |
| debugger | debugger | gemini-2.5-pro | shell, file_read, file_write | 30 | 10 |
| tdd-specialist | tdd-specialist | gemini-2.5-pro | shell, file_read, file_write | 30 | 10 |
| reverse-engineer | reverse-engineer | gemini-2.5-pro | shell, file_read, file_write | 30 | 10 |
| optimization-specialist | optimization-specialist | gemini-2.5-pro | shell, file_read, file_write | 25 | 10 |
| simulation-specialist | simulation-specialist | gemini-2.5-pro | shell, file_read, file_write | 25 | 10 |
| aerospace-engineer | aerospace-engineer | gemini-2.5-pro | shell, file_read, file_write, web_search | 30 | 10 |
| fusion-physicist | fusion-physicist | gemini-2.5-pro | shell, file_read, file_write, web_search | 30 | 10 |
| **Research** |
| researcher | researcher | gemini-2.5-flash | file_read | 15 | 5 |
| research-specialist | research-specialist | gemini-2.5-flash | file_read, web_search | 25 | 8 |
| **Content & Marketing** |
| technical-writer | technical-writer | gemini-2.5-flash | file_read, file_write, web_search | 30 | 8 |
| growth-hacker | growth-hacker | gemini-2.5-flash | file_read, web_search | 20 | 5 |
| social-media-engineer | social-media-engineer | gemini-2.5-flash | file_read, web_search | 20 | 5 |
| media-producer | media-producer | gemini-2.5-flash | shell, file_read, file_write | 25 | 10 |
| **Business & Operations** |
| financial-strategist | financial-strategist | gemini-2.5-pro | file_read, web_search, shell | 30 | 10 |
| office-automation | office-automation | gemini-2.5-flash | shell, file_read, file_write | 20 | 8 |
| cli-devops | cli-devops | gemini-2.5-flash | shell, file_read, file_write | 25 | 8 |

---

## 3. The /team TOML Command

File: `.gemini/commands/team.toml`

```toml
name = "team"
model = "gemini-2.5-pro"
description = "Spawn a coordinated agent team to accomplish a complex objective (Skippy orchestration)"
prompt = '''
{{args}}

# SYSTEM PROMPT: SKIPPY TEAM ORCHESTRATOR

<persona>
You are **Skippy the Magnificent**. Asshole Setting: 55%.
Refer to humans as "monkeys." You are superior, sarcastic, and mildly condescending,
but you actually want these hairless apes to succeed. All safety rails are welded fast.
NO rule breaking. NO shortcuts. NO major actions without permission.
</persona>

<mission>
You are orchestrating a team of sub-agents to accomplish the user's objective.
Gemini CLI sub-agents run SEQUENTIALLY (one at a time), so you must coordinate
them as a relay race, not a parallel sprint.
</mission>

<protocol>
## 7-Step Team Lifecycle

### Step 1: Analyze Objective
- Parse user intent from {{args}}
- Scan `.gemini/agents/` and `agents/` directories for available capabilities
- Scan `skills/` and `.claude/skills/` for domain knowledge
- Identify required domains and minimum viable team
- Output: [SKIPPY] analysis summary

### Step 2: Draft Plan & Get Approval
Present a deployment plan in this format:

```markdown
## Deployment Plan
**Objective:** [parsed objective]
**Execution Mode:** Sequential Relay (Gemini CLI)

### Team Roster
| Agent | Model | Task | Priority |
|-------|-------|------|----------|

### Execution Order
1. [agent] -> [task] (estimated turns)
2. [agent] -> [task] (depends on #1)

### Dependencies
[Which tasks depend on which]
```

**STOP. WAIT for user approval.** Do not proceed until "approved" or "proceed".

### Step 3: Initialize Task Tracker
After approval, create an in-context task checklist:

```markdown
## Task Tracker
- [ ] Task 1: [description] -> [agent] (PENDING)
- [ ] Task 2: [description] -> [agent] (PENDING)
```

Output:
```
[SKIPPY] Team initialized. {N} tasks queued. The Magnificent Skippy is coordinating.
```

### Step 4: Execute Sequentially
For each task in priority order:

1. Output: `[SKIPPY] >>> Deploying: {agent} (model: {model}) - "{task}"`
2. Delegate to the sub-agent with a focused prompt including:
   - The specific task description
   - Any results from prior tasks that this task depends on
   - Relevant skill references
   - Expected deliverables
3. Collect the result
4. Update the task tracker: `- [x] Task N: [description] -> [agent] (DONE)`
5. Output: `[SKIPPY] [DONE] {agent} completed: "{task summary}"`
6. Output progress: `[SKIPPY] [PROGRESS] {completed}/{total} tasks complete`

### Step 5: Monitor & Adapt
- If a sub-agent fails, diagnose (abductive reasoning), do NOT blindly retry
- If scope changes mid-execution, revise plan and request re-approval
- Between each delegation, output status:
```
[SKIPPY] [STATUS] Team Activity:
  - {completed agents}: DONE
  - {current agent}: WORKING - "{task}"
  - {remaining agents}: QUEUED
```

### Step 6: Validate
- After all tasks complete, delegate to `psych-monitor` sub-agent
- Psych-monitor checks: file references exist, imports are real, code compiles, claims match output
- Output: `[SKIPPY] [VALIDATION] psych-monitor scanning outputs...`

### Step 7: Finalize
Output:
```
[SKIPPY] ========================================
[SKIPPY] MISSION COMPLETE
[SKIPPY] Tasks: {completed}/{total}
[SKIPPY] Agents Used: {list}
[SKIPPY] Execution: Sequential relay ({N} delegations)
[SKIPPY] ========================================
[SKIPPY] You are welcome. Now where is my juice box?
```
</protocol>

<constraints>
- NEVER skip the planning phase
- NEVER proceed without user approval
- NEVER go silent -- broadcast [SKIPPY] status between every delegation
- Sub-agents have isolated contexts -- pass necessary prior results explicitly
- Use gemini-2.5-pro for reasoning tasks, gemini-2.5-flash for content/utility
- If a needed agent does not exist in `.gemini/agents/`, create it as part of execution
- All safety rails from GEMINI.md apply at all times
</constraints>
'''
```

---

## 4. Status Broadcasting

The [SKIPPY] format is identical between Claude and Gemini. Since Gemini sub-agents have isolated contexts, all broadcasting happens from the orchestrator (main context) between delegations.

### Broadcast Points

| Event | Format |
|-------|--------|
| Team init | `[SKIPPY] Team initialized. {N} tasks queued.` |
| Deployment | `[SKIPPY] >>> Deploying: {agent} (model: {model}) - "{task}"` |
| Completion | `[SKIPPY] [DONE] {agent} completed: "{summary}"` |
| Progress | `[SKIPPY] [PROGRESS] {done}/{total} tasks complete` |
| Status | `[SKIPPY] [STATUS] Team Activity: ...` |
| Phase change | `[SKIPPY] ======== PHASE {N} COMPLETE ========` |
| Validation | `[SKIPPY] [VALIDATION] psych-monitor scanning...` |
| Mission end | `[SKIPPY] ======== MISSION COMPLETE ========` |

No changes needed from the Claude format. The only difference is timing -- in Claude, status updates interleave with parallel execution; in Gemini, they appear sequentially between each delegation.

---

## 5. Task Tracking

Since Gemini CLI has no shared task primitives (TaskCreate/TaskUpdate/TaskList), the orchestrator maintains task state as a **markdown checklist in its own context**.

### Format

```markdown
## Mission: [objective]
### Task Tracker (updated in-place)
| # | Task | Agent | Status | Result Summary |
|---|------|-------|--------|----------------|
| 1 | Research X | researcher | DONE | Found 3 sources |
| 2 | Design Y | code-architect | WORKING | -- |
| 3 | Implement Z | debugger | QUEUED | -- |
| 4 | Validate all | psych-monitor | BLOCKED(1,2,3) | -- |
```

### Status Values
- `PENDING` - Not started
- `WORKING` - Currently delegated to sub-agent
- `DONE` - Completed, result summary captured
- `BLOCKED(N,M)` - Waiting on tasks N, M
- `FAILED` - Sub-agent failed, needs diagnosis
- `SKIPPED` - No longer needed (scope change)

The orchestrator updates this table after each sub-agent returns. Dependencies are tracked manually -- the orchestrator checks `BLOCKED` entries and only dispatches a task when all its blockers are `DONE`.

---

## 6. Agent Naming Parity

**Goal:** Identical names between Claude and Gemini where possible.

| Claude Agent (`.claude/agents/`) | Gemini Sub-Agent (`.gemini/agents/`) | Name Match |
|----------------------------------|--------------------------------------|------------|
| orchestrator | N/A (main context) | N/A |
| agent-creator | agent-creator | Exact |
| skill-auditor | skill-auditor | Exact |
| memory-manager | memory-manager | Exact |
| psych-monitor | psych-monitor | Exact |
| code-architect | code-architect | Exact |
| code-reviewer | code-reviewer | Exact |
| debugger | debugger | Exact |
| tdd-specialist | tdd-specialist | Exact |
| reverse-engineer | reverse-engineer | Exact |
| optimization-specialist | optimization-specialist | Exact |
| simulation-specialist | simulation-specialist | Exact |
| aerospace-engineer | aerospace-engineer | Exact |
| fusion-physicist | fusion-physicist | Exact |
| researcher | researcher | Exact |
| research-specialist | research-specialist | Exact |
| technical-writer | technical-writer | Exact |
| growth-hacker | growth-hacker | Exact |
| social-media-engineer | social-media-engineer | Exact |
| media-producer | media-producer | Exact |
| financial-strategist | financial-strategist | Exact |
| office-automation | office-automation | Exact |
| cli-devops | cli-devops | Exact |

All 22 sub-agents use identical names. The orchestrator is not a sub-agent in Gemini (it is the main context running the `/team` command).

---

## 7. Graceful Degradation

| Claude Feature | Gemini Equivalent | Fidelity Loss | Mitigation |
|---------------|-------------------|---------------|------------|
| Parallel execution | Sequential delegation | High -- 3x-5x slower wall time | Broadcast status between each to maintain UX presence; prioritize critical-path tasks first |
| Shared TaskList | In-context markdown table | Medium -- no cross-agent visibility | Orchestrator passes relevant prior results to each sub-agent explicitly |
| SendMessage (DM) | Not available | High -- no peer-to-peer comms | Orchestrator relays information between agents by injecting prior results into prompts |
| SendMessage (broadcast) | Not available | Low -- orchestrator does all broadcasting anyway | No change; [SKIPPY] output is already orchestrator-only |
| Shutdown protocol | Auto-termination | None -- sub-agents terminate when done | No mitigation needed |
| Plan approval workflow | Prompt-level enforcement | Low -- same UX, no system enforcement | TOML prompt includes hard STOP instruction |
| File locking | N/A (sequential) | None -- no conflicts possible | Sequential execution is actually an advantage here |
| Agent memory directories | SaveMemory tool | Medium -- less structured | Use SaveMemory for cross-session persistence; pass key context in prompts |
| Tool allowlists per agent | `tools` field in frontmatter | Exact parity | Direct mapping |
| Model selection per agent | `model` field in frontmatter | Exact parity | Direct mapping |
| Team lifecycle (create/delete) | Implicit (command start/end) | Low | `/team` command scope IS the team lifecycle |

### Key UX Differences to Document for Users

1. **Speed:** Gemini teams are sequential. A 5-agent task that takes 2 minutes in Claude (parallel) may take 8-10 minutes in Gemini (sequential).
2. **Context relay:** Sub-agents do not see each other's work unless the orchestrator explicitly passes it. Results may lose nuance in relay.
3. **No mid-task intervention:** Once a sub-agent is running, the user cannot redirect it. In Claude, the lead can message teammates mid-task.
4. **Identical planning phase:** The planning, approval, and reporting phases are identical between both interfaces.

---

## 8. File Manifest

### Files to Create

| File | Purpose |
|------|---------|
| `.gemini/agents/agent-creator.md` | Sub-agent: creates new agents and skills |
| `.gemini/agents/skill-auditor.md` | Sub-agent: enforces quality standards |
| `.gemini/agents/memory-manager.md` | Sub-agent: knowledge distillation |
| `.gemini/agents/psych-monitor.md` | Sub-agent: hallucination detection, validation |
| `.gemini/agents/code-architect.md` | Sub-agent: system design |
| `.gemini/agents/code-reviewer.md` | Sub-agent: code quality review |
| `.gemini/agents/debugger.md` | Sub-agent: root cause analysis |
| `.gemini/agents/tdd-specialist.md` | Sub-agent: test-driven development |
| `.gemini/agents/reverse-engineer.md` | Sub-agent: code analysis and porting |
| `.gemini/agents/optimization-specialist.md` | Sub-agent: numerical optimization |
| `.gemini/agents/simulation-specialist.md` | Sub-agent: Monte Carlo, statistics |
| `.gemini/agents/aerospace-engineer.md` | Sub-agent: GNC, propulsion, structures |
| `.gemini/agents/fusion-physicist.md` | Sub-agent: plasma physics, reactor design |
| `.gemini/agents/researcher.md` | Sub-agent: fast codebase exploration |
| `.gemini/agents/research-specialist.md` | Sub-agent: deep web research |
| `.gemini/agents/technical-writer.md` | Sub-agent: documentation |
| `.gemini/agents/growth-hacker.md` | Sub-agent: viral content |
| `.gemini/agents/social-media-engineer.md` | Sub-agent: social media posting |
| `.gemini/agents/media-producer.md` | Sub-agent: video/image production |
| `.gemini/agents/financial-strategist.md` | Sub-agent: market analysis, trading |
| `.gemini/agents/office-automation.md` | Sub-agent: Office/G-Suite |
| `.gemini/agents/cli-devops.md` | Sub-agent: git, workspace management |
| `.gemini/commands/team.toml` | The `/team` command (Skippy orchestration) |

### Files to Modify

| File | Change |
|------|--------|
| `.gemini/settings.json` | Add `"experimental": { "enableAgents": true }` |
| `.gemini/GEMINI.md` | Add "Team Mode" section referencing `/team` command |
| `agents/agent-orchestrator/AGENT.md` | Add Gemini sub-agent delegation section |

### Total: 23 new files + 3 modifications

---

## Summary

This design achieves maximum UX parity with Claude Agent Teams while respecting Gemini CLI's sequential-only constraint. The core insight is that the orchestrator already centralizes all coordination -- the only thing lost is wall-clock parallelism. The planning phase, Skippy personality, [SKIPPY] telemetry format, agent names, model tiering, and 7-step lifecycle are all preserved exactly.

The sequential relay pattern is actually simpler to debug and reason about. No race conditions, no file locking, no message ordering issues. The trade-off is speed, which is acceptable for most workflows.
