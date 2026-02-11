---
name: arxiv-parser
description: "Search and analyze scientific papers from ArXiv. Use when conducting literature reviews or finding prior art."
---

# ArXiv Parser

Extract and analyze scientific papers from ArXiv.

## Search Strategies

### By Category
- astro-ph: Astrophysics
- cs.AI: Artificial Intelligence
- physics.plasm-ph: Plasma Physics
- physics.space-ph: Space Physics

### By Keywords
```
Search: "spacecraft attitude control" AND "neural network"
```

### By Author/Affiliation
```
au:Smith_J AND affiliation:NASA
```

## Paper Analysis Template

```markdown
## Paper Summary

### Title
[Full title]

### Authors
[Names and affiliations]

### ArXiv ID
[e.g., 2401.12345]

### Key Contributions
1. [Main contribution]
2. [Secondary contribution]

### Methodology
[Brief description of approach]

### Results
[Key findings with numbers]

### Relevance
[Why this matters for our work]

### Citation
```bibtex
@article{author2024title,
  title={...},
  author={...},
  journal={arXiv preprint arXiv:2401.12345},
  year={2024}
}
```
```

## Quality Indicators

| Signal | Meaning |
|--------|---------|
| Many citations | Influential work |
| Recent submission | Cutting edge |
| Known authors | Established expertise |
| Journal submission | Peer review pending |

## Use Cases

- Literature review for new projects
- Finding prior art
- Identifying state-of-the-art methods
- Tracking research trends
