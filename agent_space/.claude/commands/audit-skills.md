# Audit Skills Command

Validates skill definitions in agent_space/skills/ for quality and consistency.

## Usage

```
/audit-skills [scope]
```

## Scopes

- `all` - Audit all skills (default)
- `[domain]` - Audit specific domain (e.g., `coding`, `aerospace`)
- `[skill-name]` - Audit single skill

## Validation Checks

### Structure
- [ ] SKILL.md exists in skill directory
- [ ] Frontmatter contains required fields (name, description)
- [ ] Usage examples are provided

### Quality
- [ ] Description clearly states when to use
- [ ] Instructions are actionable
- [ ] No placeholder content
- [ ] Examples are realistic

### Consistency
- [ ] Naming follows convention (lowercase, hyphens)
- [ ] Category placement is correct
- [ ] No duplicate capabilities

## Output

```markdown
## Skill Audit Report

### Summary
- Total skills: N
- Passed: N
- Failed: N
- Warnings: N

### Issues
| Skill | Issue | Severity |
|-------|-------|----------|
| [name] | [description] | ERROR/WARN |

### Recommendations
[Specific improvements suggested]
```
