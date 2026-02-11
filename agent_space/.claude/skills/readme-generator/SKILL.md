---
name: readme-generator
description: "Generate README files and Product Requirements Documents. Use when creating software documentation."
---

# README/PRD Generator

Generate software documentation.

## README Template

```markdown
# Project Name

Brief description (1-2 sentences).

## Features

- Feature 1
- Feature 2
- Feature 3

## Installation

\`\`\`bash
pip install package-name
\`\`\`

## Quick Start

\`\`\`python
from package import Thing
thing = Thing()
thing.do_stuff()
\`\`\`

## Configuration

| Option | Default | Description |
|--------|---------|-------------|
| option1 | value | What it does |

## API Reference

### `function_name(arg1, arg2)`

Description of what it does.

**Parameters:**
- `arg1` (type): Description
- `arg2` (type): Description

**Returns:**
- (type): Description

## Contributing

See CONTRIBUTING.md

## License

MIT License
```

## PRD Template

```markdown
# Product Requirements Document

## Overview

### Problem Statement
[What problem are we solving?]

### Objective
[What does success look like?]

## Goals & Non-Goals

### Goals
- [ ] Goal 1
- [ ] Goal 2

### Non-Goals
- [ ] Explicitly not doing X

## User Stories

### Persona: [Name]
As a [role], I want [capability] so that [benefit].

**Acceptance Criteria:**
- [ ] Criterion 1
- [ ] Criterion 2

## Technical Requirements

### Functional
1. System must do X
2. System must handle Y

### Non-Functional
- Performance: [requirements]
- Security: [requirements]
- Scalability: [requirements]

## Success Metrics

| Metric | Current | Target |
|--------|---------|--------|
| Metric 1 | X | Y |

## Timeline

| Milestone | Date |
|-----------|------|
| Phase 1 | TBD |
| Phase 2 | TBD |

## Open Questions

- [ ] Question 1
- [ ] Question 2
```

## Documentation Best Practices

- Keep it up to date
- Include working examples
- Document edge cases
- Link to related docs
