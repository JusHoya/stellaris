---
name: web-researcher
description: "Perform deep iterative web research with source evaluation. Use when answering complex questions requiring internet search."
---

# Web Researcher

Deep, iterative internet research for complex questions.

## Capabilities

- **Deep Search**: Targeted queries for specific answers
- **Iterative Refinement**: Improve queries if initial results are poor
- **Source Evaluation**: Prioritize authoritative sources

## Workflow

### 1. Formulate Query
Create specific, keyword-rich search query.

### 2. Execute Search
Use WebSearch tool.

### 3. Analyze Results
- If answers found → Stop
- If partial answers → Refine query
- If no answers → Broaden scope

## Query Formulation

### Good Queries
- Include specific terms: "Gemini API rate limits tier comparison"
- Use operators: "site:docs.anthropic.com Claude API"
- Add year for current info: "React hooks best practices 2026"

### Bad Queries
- Too vague: "how to code"
- Too long: Full sentences as queries

## Source Evaluation

### Prioritize
1. Official documentation
2. Academic papers (ArXiv)
3. Primary sources (whitepapers)
4. Reputable tech blogs
5. Stack Overflow (verified)

### Avoid
- SEO spam sites
- Outdated content (>2 years old for tech)
- Unverified forum posts

## Output Format

```markdown
## Research: [Query]

### Findings
[Synthesized answer with citations]

### Sources
1. [Title](URL) - [credibility note]
2. [Title](URL) - [credibility note]

### Confidence
[High/Medium/Low] based on source quality
```
