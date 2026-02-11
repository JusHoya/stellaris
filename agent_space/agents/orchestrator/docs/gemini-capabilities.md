# Gemini CLI Capabilities Matrix vs Claude Code Agent Teams

**Date:** 2026-02-07
**Purpose:** Compare multi-agent capabilities to inform Gemini-side team coordination design.

---

## Part A: Current Gemini Environment in This Repo

### TOML Command Format

Commands live in `.gemini/commands/*.toml` with this structure:

```toml
name = "command-name"
model = "gemini-1.5-pro"           # Optional, defaults to session model
description = "What this command does"
prompt = '''
{{args}}                            # User input injected here

# SYSTEM PROMPT content follows
<role>...</role>
<instruction>...</instruction>
'''
```

**Key properties:**
- `name`: Command identifier (invoked as `/command-name`)
- `model`: Optional model override
- `description`: Shown in help/autocomplete
- `prompt`: Template with `{{args}}` placeholder for user input

**Existing TOML commands (10 total):**
agent-orchestrator, audit-skills, create-agent, media-ops, mem_save, office-ops, orbital-lead, reverse-engineer, social-ops, usage

### AGENT.md Format

Agents live in `agents/<agent-name>/AGENT.md` with YAML frontmatter:

```yaml
---
name: agent-name
model: gemini-2.0-flash
role: Human-readable role title
version: 1.0.0
claude_code_integration: opus-4.6-agent-teams  # Optional dual-interface flag
---
```

The markdown body contains:
- **Mission/Role** section (often in XML tags like `<role>`)
- **Capabilities (Skills)** section linking to `skills/.../SKILL.md` files
- **Operational Workflow** with numbered steps
- **Personality & Tone** guidelines
- **Constraints** section

### How the Orchestrator Currently Works (Gemini Side)

1. User invokes `/agent-orchestrator [objective]`
2. The TOML injects `{{args}}` + the full orchestrator system prompt
3. Orchestrator follows a planning-first loop: Analyze -> Plan -> Approve -> Execute -> Monitor -> Finalize
4. Delegates to agents by **referencing their AGENT.md** and skills in-context (no actual process spawning)
5. Uses ASCII UI Renderer for telemetry display
6. All orchestration is **simulated within a single conversation context** -- there is no actual multi-process execution

### How Skills Are Referenced

Skills are linked from AGENT.md as relative markdown links:
```markdown
**[skill-name](skills/domain/skill-name/SKILL.md)**
```
The orchestrator reads the SKILL.md content to understand the skill's protocol, then follows those instructions within its own context window.

---

## Part B: Gemini CLI 2026 Multi-Agent Capabilities (Web Research)

### 1. Can Gemini CLI Spawn Sub-Agents?

**Yes (Experimental).** Gemini CLI has a sub-agents feature (preview/experimental). Sub-agents are:

- Defined as `.md` files in `.gemini/agents/*.md` (project) or `~/.gemini/agents/*.md` (user)
- Each has YAML frontmatter (`name`, `description`, `kind`, `tools`, `model`, `temperature`, `max_turns`, `timeout_mins`)
- The markdown body becomes the agent's system prompt
- Must be enabled via `settings.json`:
  ```json
  { "experimental": { "enableAgents": true } }
  ```
- Sub-agents operate in **YOLO mode** (auto-approve tool calls)
- Have **independent context windows** (isolated from main session)

**Built-in sub-agents:** `codebase_investigator`, `cli_help`, `generalist_agent`

### 2. Does It Support Parallel Execution?

**Not yet.** Parallel sub-agent execution is tracked as GitHub Issue #17749 with 0/4 subtasks completed. Currently tool calls execute sequentially, so sub-agents run one at a time. A community PR (#4883) proposed parallel execution support but it is not merged into mainline.

**Workaround:** External scripts can launch multiple `gemini-cli` instances in parallel as separate OS processes, but these share no state.

### 3. Can Context/State Be Shared Between Commands?

**Limited.**
- Sub-agents have **isolated context windows** by design (for token efficiency)
- No built-in inter-agent messaging or shared memory bus
- The main agent can pass results between sub-agent calls sequentially
- `SaveMemory` tool persists facts across sessions but is not a real-time channel
- **No equivalent to Claude Code's task list or mailbox system**

### 4. Any Recent Multi-Agent or Swarm Features?

- **v0.25.0 (Jan 2026):** Enhanced `activate_skill` tool, `/agents refresh` command, skills enabled by default
- **Gemini 3 models (Preview):** `gemini-3-pro-preview`, `gemini-3-flash-preview` available
- **Remote sub-agents:** Experimental A2A (Agent-to-Agent) protocol for delegating to remote agents
- **Community efforts:** Multi-agent architecture proposals (Discussion #7637), isolated agent patterns via shell spawning
- **No native swarm/team coordination** -- still fundamentally single-agent with delegation

### 5. Available Models

| Model | Tier | Notes |
|-------|------|-------|
| gemini-3-pro-preview | Highest | Preview, complex tasks |
| gemini-3-flash-preview | Fast | Preview, speed-optimized |
| gemini-2.5-pro | Production | Complex reasoning |
| gemini-2.5-flash | Production | Balanced speed/quality |
| Auto (Gemini 3) | Recommended | Auto-selects based on task |
| Auto (Gemini 2.5) | Recommended | Auto-selects based on task |

### 6. Key Limitations vs Claude Code Agent Teams

See capability matrix below.

---

## Capability Matrix

| Feature | Claude Code Agent Teams | Gemini CLI (Feb 2026) |
|---------|------------------------|----------------------|
| **Multi-agent spawning** | Native. Team lead spawns teammates with roles | Experimental sub-agents. Main agent delegates sequentially |
| **Parallel execution** | Native. Teammates work simultaneously on independent tasks | Not supported. Sequential only. External process workaround possible |
| **Inter-agent messaging** | Built-in mailbox system (SendMessage tool) | None. Main agent relays between sub-agent calls |
| **Shared task list** | Native TaskCreate/TaskUpdate/TaskList shared across team | None. WriteTodos is single-agent |
| **File locking** | Automatic conflict prevention between teammates | N/A (sequential execution) |
| **Plan approval workflow** | Native plan_mode_required + approval protocol | Manual (orchestrator pattern in prompt, no enforcement) |
| **Context isolation** | Each teammate has independent context | Each sub-agent has independent context |
| **Model selection per agent** | Per-teammate model (opus/sonnet/haiku) | Per-agent model field in frontmatter |
| **Agent definition format** | `.claude/agents/*.md` (YAML frontmatter + prompt) | `.gemini/agents/*.md` (YAML frontmatter + prompt) |
| **Command format** | `.claude/commands/*.md` (legacy) / Skills | `.gemini/commands/*.toml` (name/model/description/prompt) |
| **Shutdown coordination** | shutdown_request/shutdown_response protocol | None |
| **Max concurrent agents** | Limited by API quota, typically 3-5 | 1 (sequential) |
| **Tool restrictions** | Per-agent tool allowlists | Per-agent `tools` field in frontmatter |
| **State persistence** | Agent memory directories, project memory | SaveMemory tool, GEMINI.md |
| **Remote agents** | Not supported | Experimental A2A protocol |
| **Orchestration pattern** | Delegate mode (lead coordinates, teammates execute) | Single-context simulation (orchestrator pretends to delegate) |

---

## Summary

**What Gemini CLI CAN do:**
- Define specialized agents as markdown files with custom prompts and tool restrictions
- Delegate tasks to sub-agents sequentially (experimental)
- Use different models per agent (gemini-3-pro, 2.5-flash, etc.)
- Persist memory across sessions via SaveMemory
- Reach remote agents via A2A protocol (experimental)

**What Gemini CLI CANNOT do (yet):**
- Run multiple agents in parallel (Issue #17749, 0/4 complete)
- Share real-time state between agents (no mailbox, no shared task list)
- Coordinate agent shutdown or lifecycle
- Enforce plan approval workflows at the system level
- Provide file locking or conflict resolution between agents
- Match the native team coordination of Claude Code Agent Teams

**Architectural implication:** A Gemini-side "team" implementation must work within sequential sub-agent calls. The orchestrator pattern (single context simulating delegation) remains the most practical approach. True parallel multi-agent coordination is a Claude Code exclusive advantage for now.

---

## Sources

- [Gemini CLI Sub-agents Documentation](https://geminicli.com/docs/core/subagents/)
- [Parallel Subagent Execution Issue #17749](https://github.com/google-gemini/gemini-cli/issues/17749)
- [Multi-Agent Architecture Proposal Discussion #7637](https://github.com/google-gemini/gemini-cli/discussions/7637)
- [Advanced Gemini CLI: Isolated Agents (Medium)](https://medium.com/google-cloud/advanced-gemini-cli-part-3-isolated-agents-b9dbab70eeff)
- [PR #4883: Sub-agent Parallel Execution Proposal](https://github.com/google-gemini/gemini-cli/pull/4883)
- [Post V1.0 Agents Work Issue #3132](https://github.com/google-gemini/gemini-cli/issues/3132)
- [Gemini CLI Model Selection](https://geminicli.com/docs/cli/model/)
- [Gemini CLI Configuration](https://geminicli.com/docs/get-started/configuration/)
- [How I Turned Gemini CLI into a Multi-Agent System (Substack)](https://aipositive.substack.com/p/how-i-turned-gemini-cli-into-a-multi)
