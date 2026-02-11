---
name: scientific-writing
description: "Structure academic papers with LaTeX formatting and citation management. Use when writing conference or journal papers."
---

# Scientific Writing

Academic paper structure and formatting.

## Paper Structure

### Conference Paper (8 pages)
1. **Title** (with authors, affiliations)
2. **Abstract** (150-300 words)
3. **Introduction** (1-1.5 pages)
4. **Related Work** (0.5-1 page)
5. **Methodology** (2-3 pages)
6. **Experiments/Results** (2 pages)
7. **Discussion** (0.5 page)
8. **Conclusion** (0.5 page)
9. **References**

### Abstract Template
```
[Problem statement - 1 sentence]
[Why it matters - 1 sentence]
[Our approach - 1-2 sentences]
[Key results - 1-2 sentences]
[Implications - 1 sentence]
```

## LaTeX Basics

### Document Structure
```latex
\documentclass[conference]{IEEEtran}
\usepackage{amsmath,graphicx,hyperref}

\title{Paper Title}
\author{\IEEEauthorblockN{Author Name}
\IEEEauthorblockA{Affiliation}}

\begin{document}
\maketitle
\begin{abstract}
Abstract text here.
\end{abstract}

\section{Introduction}
Content...

\bibliographystyle{IEEEtran}
\bibliography{references}
\end{document}
```

### Equations
```latex
\begin{equation}
E = mc^2 \label{eq:einstein}
\end{equation}

As shown in Equation~\ref{eq:einstein}...
```

### Figures
```latex
\begin{figure}[t]
\centering
\includegraphics[width=\columnwidth]{figure.pdf}
\caption{Caption text.}
\label{fig:example}
\end{figure}
```

## Citation Style

### In-text
- Single: [1] or Smith et al. [1]
- Multiple: [1, 2, 5-7]
- Narrative: Smith and Jones [1] showed that...

### BibTeX Entry
```bibtex
@article{smith2024example,
  title={Paper Title},
  author={Smith, John and Jones, Jane},
  journal={Journal Name},
  volume={42},
  pages={1--10},
  year={2024}
}
```

## Writing Guidelines

### Active vs Passive
- Active: "We propose a method..."
- Passive: "A method is proposed..." (less preferred)

### Hedging
- "The results suggest..."
- "This may indicate..."
- "It appears that..."

### Common Errors
- "very unique" → "unique"
- "in order to" → "to"
- "due to the fact that" → "because"
