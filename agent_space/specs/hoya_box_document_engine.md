# Hoya Box Document Engine - Architecture Specification

## Overview
A high-fidelity document generation pipeline that converts Markdown source with embedded visual directives into "magazine-quality" PDFs. It prioritizes the "Hoya Box" aesthetic (Cyberpunk/Sci-Fi/Neon) using HTML/CSS + WeasyPrint/Puppeteer over traditional LaTeX.

## 1. File Structure
Standardized project layout for white papers:
```
/projects/{project_name}/
├── content/
│   ├── main.md            # The source text
│   └── metadata.yaml      # Title, Author, Version, Date
├── assets/
│   ├── images/            # Static images (logos, photos)
│   ├── generated/         # Programmatically created charts/diagrams
│   └── styles/            # CSS files (hoya-box.css)
├── artifacts/
│   └── document.html      # Intermediate HTML build
└── dist/
    └── {project_name}.pdf # Final Output
```

## 2. Visual Identity ("Hoya Box" Standards)
*   **Colors:**
    *   Background: `#0B0C10` (Dark Matter)
    *   Text: `#C5C6C7` (Starlight)
    *   Accent 1: `#66FCF1` (Neon Cyan) - Headers, Primary Data
    *   Accent 2: `#45A29E` (Muted Cyan) - Borders, Secondary Data
    *   Highlight: `#BC13FE` (Electric Purple) - Callouts, Alerts
*   **Fonts:**
    *   Headings: `Orbitron` or `Montserrat` (Bold, Uppercase)
    *   Body: `Inter` or `Roboto` (Clean sans-serif)
    *   Code: `Fira Code` or `JetBrains Mono`

## 3. Visual Generation (`infographic-generator` Skill)
The `media-producer` agent will implement this skill.
*   **Input:** specialized markdown code blocks.
    *   `::: mermaid` -> Rendered via `mmdc` (Mermaid CLI) to SVG.
    *   `::: plot` -> Python/Matplotlib/Plotly script -> PNG.
    *   `::: graphviz` -> `dot` -> SVG.
*   **Output:** High-res assets saved to `assets/generated/`.
*   **Style Injection:** All generation scripts MUST inject Hoya Box colors into the graph config.

## 4. Document Compilation (`document-compiler` Skill)
The `technical-writer` agent will implement this skill.
*   **Pipeline:**
    1.  **Pre-process:** Parse `main.md`. Identify `:::` directives.
    2.  **Generate:** Call `infographic-generator` for each directive. Replace directive with `![Alt](assets/generated/xyz.png)`.
    3.  **Convert:** `pandoc` or `python-markdown` -> HTML.
    4.  **Style:** Inject `<link rel="stylesheet" href="assets/styles/hoya-box.css">`.
    5.  **Render:** `weasyprint document.html document.pdf`.

## 5. Agent Integration
*   `white-paper-developer` writes the `main.md`.
*   It explicitly invokes `infographic-generator` for complex figures.
*   It invokes `document-compiler` to finalize.
