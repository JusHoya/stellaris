# Skill: Document Compiler

## `document-compiler`

### Description
Compiles Markdown source documents, embedded with visual directives, into high-fidelity, styled PDFs, leveraging the "Hoya Box" visual identity.

### Instructions
To compile a document, provide the path to the project directory containing your `main.md` and `metadata.yaml` files. The skill will process visual directives, apply styling, and generate a PDF in the `dist/` directory.

**Usage:**
```bash
# Assuming current working directory is the project root (e.g., /projects/{project_name}/)
document-compiler --project-path .
```
or
```bash
document-compiler --project-path /projects/my_awesome_project
```

**Input Requirements:**
*   A `main.md` file located at `{project_path}/content/main.md`. This file contains the primary Markdown content and can include visual directives.
*   A `metadata.yaml` file located at `{project_path}/content/metadata.yaml` (optional, but recommended for document metadata).
*   A CSS stylesheet at `{project_path}/assets/styles/hoya-box.css` for visual styling.

**Pipeline Steps:**

1.  **Pre-processing Visual Directives:**
    *   The `main.md` file will be parsed to identify custom Markdown code blocks for visual generation:
        *   `::: mermaid` (Mermaid diagrams)
        *   `::: plot` (Python/Matplotlib/Plotly scripts)
        *   `::: graphviz` (Graphviz DOT language)
    *   Each identified block's content will be extracted for subsequent generation.

2.  **Generating Visuals with `infographic-generator`:**
    *   For each visual directive found, the `infographic-generator` skill will be invoked.
    *   The content of the `:::` block (e.g., Mermaid code, Python plot script) will be passed to `infographic-generator`.
    *   Generated images (PNG/SVG) will be saved to `{project_path}/assets/generated/`.
    *   In `main.md`, the original `:::` block will be replaced with a standard Markdown image link, e.g., `![Alt Text](assets/generated/my_diagram.png)`.

3.  **Markdown to HTML Conversion:**
    *   The processed `main.md` (with image links) will be converted to an intermediate HTML file (e.g., `{project_path}/artifacts/document.html`) using a tool like `pandoc` or `python-markdown`.
    *   Metadata from `metadata.yaml` can be incorporated into the HTML header or title.

4.  **Styling HTML with Hoya Box CSS:**
    *   A `<link rel="stylesheet" href="assets/styles/hoya-box.css">` tag will be programmatically injected into the `<head>` section of the generated HTML.
    *   The `hoya-box.css` file should define the visual identity:
        *   **Fonts:** `Inter` or `Roboto` (sans-serif) for body text, `Orbitron` (sans-serif, bold, uppercase) for headings.
        *   **Colors:** `#0B0C10` (Dark Matter - background), `#C5C6C7` (Starlight - primary text), `#66FCF1` (Neon Cyan - accents, primary data), `#BC13FE` (Electric Purple - highlights, callouts).
        *   **Layout:** Two-column text layout for body content, with figures configured to span full width where appropriate. Glassmorphism-styled sidebars for supplementary information.

5.  **Rendering HTML to PDF:**
    *   The styled HTML file (`{project_path}/artifacts/document.html`) will be converted into a PDF document using `weasyprint` or `puppeteer` (for more advanced rendering/JavaScript support).
    *   The final PDF will be saved to `{project_path}/dist/{project_name}.pdf`.

**Error Handling:**
*   Any errors encountered during the pre-processing, visual generation, conversion, or rendering stages will be logged.
*   A detailed log file will be generated at `{project_path}/logs/compilation.log` containing timestamps, error descriptions, and stack traces if available.
*   If PDF generation fails, a placeholder PDF or an error message will be generated in `dist/` indicating the failure, and the log file will provide specifics.

### Examples

**Input Command:**
```bash
document-compiler --project-path /projects/my_research_paper
```

**Expected Project Structure:**
```
/projects/my_research_paper/
├── content/
│   ├── main.md
│   └── metadata.yaml
├── assets/
│   ├── styles/
│   │   └── hoya-box.css
│   └── generated/  # This directory will be populated by infographic-generator
├── artifacts/      # This directory will contain intermediate HTML
└── dist/           # This directory will contain the final PDF and potentially error PDFs
```

**Expected Output (on success):**
A PDF file will be created at `/projects/my_research_paper/dist/my_research_paper.pdf`.

**Expected Output (on failure):**
An error message or placeholder PDF in `/projects/my_research_paper/dist/` and a log file at `/projects/my_research_paper/logs/compilation.log` detailing the error.
