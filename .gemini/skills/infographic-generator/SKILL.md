
# Skill: Infographic Generator

## `infographic-generator`

### Description
Generates high-fidelity technical diagrams and charts from code/text descriptions, adhering to the "Hoya Box" visual identity.

### Instructions
This skill takes a text description or code block (Mermaid, Graphviz, Matplotlib/Python) and generates a high-fidelity image file (PNG/SVG).

**Supported Formats:**

1.  **Mermaid:** Provide Mermaid code to generate flowcharts, sequence diagrams, etc.
    *   **Input:** Mermaid code string.
    *   **Tool:** `mmdc` (Mermaid CLI) or a Python wrapper.
    *   **Visual Identity:** Background transparent or `#0B0C10`, lines/text `#66FCF1`, `#C5C6C7`, accents `#BC13FE`, `#45A29E`, font `Roboto` or `Arial`.

2.  **Graphviz:** Provide Graphviz DOT language code to generate directed graphs.
    *   **Input:** Graphviz DOT code string.
    *   **Tool:** `dot` command or `graphviz` Python library.
    *   **Visual Identity:** Background transparent or `#0B0C10`, lines/text `#66FCF1`, `#C5C6C7`, accents `#BC13FE`, `#45A29E`, font `Roboto` or `Arial`.

3.  **Plotly/Matplotlib:** Provide Python code that generates and saves a figure.
    *   **Input:** Python code block.
    *   **Tool:** Execute Python code.
    *   **Visual Identity:** Background transparent or `#0B0C10`, lines/text `#66FCF1`, `#C5C6C7`, accents `#BC13FE`, `#45A29E`, font `Roboto` or `Arial`.

**Visual Identity (Enforced):**
*   **Background:** Transparent or `#0B0C10`
*   **Lines/Text:** `#66FCF1` (Cyan), `#C5C6C7` (Light Grey)
*   **Accents:** `#BC13FE` (Purple), `#45A29E` (Teal)
*   **Font:** `Roboto` or `Arial` (sans-serif)

**Output:**
Generated image files (PNG/SVG) will be saved to `assets/generated/{filename}.{ext}`.

**Error Handling:**
If image generation fails for any reason, a placeholder image containing the error text will be generated instead.

### Examples

**Mermaid Example (Flowchart):**

**Input Code:**
```mermaid
graph TD;
    A[Start] --> B{Decision};
    B -- Yes --> C[Process A];
    B -- No --> D[Process B];
    C --> E[End];
    D --> E;
```

**Expected Output:**
A PNG or SVG file named `flowchart.png` (or `.svg`) in `assets/generated/` depicting the flowchart with Hoya Box styling.

**Graphviz Example (Directed Graph):**

**Input Code:**
```dot
digraph G {
    node [shape=box, style=filled, fillcolor="#0B0C10", fontname="Roboto", fontsize=12, fontcolor="#66FCF1"];
    edge [color="#45A29E"];
    "Node 1" -> "Node 2";
    "Node 2" -> "Node 3";
    "Node 1" -> "Node 3";
}
```

**Expected Output:**
A PNG or SVG file named `directed_graph.png` (or `.svg`) in `assets/generated/` depicting the directed graph with Hoya Box styling.

**Matplotlib Example (Simple Plot):**

**Input Code:**
```python
import matplotlib.pyplot as plt
import numpy as np

# Hoya Box Visual Identity
plt.rcParams['figure.facecolor'] = '#0B0C10'
plt.rcParams['axes.facecolor'] = '#0B0C10'
plt.rcParams['text.color'] = '#66FCF1'
plt.rcParams['axes.labelcolor'] = '#66FCF1'
plt.rcParams['xtick.color'] = '#C5C6C7'
plt.rcParams['ytick.color'] = '#C5C6C7'
plt.rcParams['axes.edgecolor'] = '#45A29E'
plt.rcParams['grid.color'] = '#45A29E'
plt.rcParams['font.family'] = 'sans-serif'
plt.rcParams['font.sans-serif'] = ['Roboto', 'Arial']

x = np.linspace(0, 10, 100)
y = np.sin(x)

fig, ax = plt.subplots()
ax.plot(x, y, color='#BC13FE', linewidth=2)
ax.set_title('Sine Wave')
ax.set_xlabel('X-axis')
ax.set_ylabel('Y-axis')
ax.grid(True, linestyle='--', alpha=0.6)

plt.savefig('assets/generated/sine_wave.png', transparent=True)
plt.close(fig)
```

**Expected Output:**
A PNG file named `sine_wave.png` in `assets/generated/` depicting the sine wave plot with Hoya Box styling.
