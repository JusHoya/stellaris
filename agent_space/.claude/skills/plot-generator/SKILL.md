---
name: plot-generator
description: "Generate Matplotlib charts and scientific visualizations. Use when creating data plots and figures."
---

# Plot Generator

Generate Python/Matplotlib charts and visualizations.

## Standard Templates

### Line Plot
```python
import matplotlib.pyplot as plt
import numpy as np

fig, ax = plt.subplots(figsize=(10, 6))
ax.plot(x, y, 'b-', linewidth=2, label='Data')
ax.set_xlabel('X Label')
ax.set_ylabel('Y Label')
ax.set_title('Title')
ax.legend()
ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig('plot.png', dpi=150)
```

### Histogram
```python
fig, ax = plt.subplots(figsize=(10, 6))
ax.hist(data, bins=50, edgecolor='black', alpha=0.7)
ax.axvline(np.mean(data), color='r', linestyle='--', label=f'Mean: {np.mean(data):.2f}')
ax.set_xlabel('Value')
ax.set_ylabel('Frequency')
ax.legend()
plt.tight_layout()
plt.savefig('histogram.png', dpi=150)
```

### Scatter Plot
```python
fig, ax = plt.subplots(figsize=(10, 6))
scatter = ax.scatter(x, y, c=colors, s=sizes, alpha=0.6, cmap='viridis')
plt.colorbar(scatter, label='Color Scale')
ax.set_xlabel('X Label')
ax.set_ylabel('Y Label')
plt.tight_layout()
plt.savefig('scatter.png', dpi=150)
```

### Multi-Panel
```python
fig, axes = plt.subplots(2, 2, figsize=(12, 10))
axes[0, 0].plot(x1, y1)
axes[0, 1].scatter(x2, y2)
axes[1, 0].bar(categories, values)
axes[1, 1].hist(data)
plt.tight_layout()
plt.savefig('multipanel.png', dpi=150)
```

## Style Guidelines

### Color Palettes
- Sequential: `viridis`, `plasma`
- Diverging: `coolwarm`, `RdBu`
- Categorical: `tab10`, `Set2`

### Figure Sizes
- Single plot: (10, 6)
- Multi-panel: (12, 10)
- Wide format: (14, 5)

### Export Settings
- dpi=150 for presentations
- dpi=300 for publications
- Format: PNG for web, PDF for papers

## Scientific Plotting

### Error Bars
```python
ax.errorbar(x, y, yerr=errors, fmt='o', capsize=5)
```

### Log Scale
```python
ax.set_yscale('log')
```

### Confidence Intervals
```python
ax.fill_between(x, y_lower, y_upper, alpha=0.3)
```
