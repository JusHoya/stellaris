---
name: simulation-engine
description: "Run Monte Carlo simulations with reproducible randomness and sensitivity analysis. Use when modeling uncertain systems."
---

# Simulation Engine

Monte Carlo simulations and statistical analysis.

## Core Pattern

```python
import numpy as np
from typing import Callable, Dict, Any

def monte_carlo(
    model: Callable,
    n_iterations: int,
    seed: int = 42,
    **params
) -> Dict[str, Any]:
    """
    Run Monte Carlo simulation with reproducible randomness.
    """
    np.random.seed(seed)
    results = []

    for i in range(n_iterations):
        sample = model(**params)
        results.append(sample)

    return {
        'mean': np.mean(results),
        'std': np.std(results),
        'min': np.min(results),
        'max': np.max(results),
        'ci_95': np.percentile(results, [2.5, 97.5]),
        'raw': results
    }
```

## Input Distributions

```python
# Normal
samples = np.random.normal(mu, sigma, n)

# Uniform
samples = np.random.uniform(low, high, n)

# Weibull
samples = np.random.weibull(a, n) * scale

# Log-normal
samples = np.random.lognormal(mean, sigma, n)

# Truncated normal
from scipy.stats import truncnorm
samples = truncnorm.rvs((low-mu)/sigma, (high-mu)/sigma, loc=mu, scale=sigma, size=n)
```

## Sensitivity Analysis

```python
def sensitivity_analysis(model, base_params, param_ranges, n_samples=1000):
    """
    Analyze how output varies with each input parameter.
    """
    results = {}
    for param, (low, high) in param_ranges.items():
        param_results = []
        for value in np.linspace(low, high, n_samples):
            params = base_params.copy()
            params[param] = value
            param_results.append(model(**params))
        results[param] = {
            'values': np.linspace(low, high, n_samples),
            'outputs': param_results,
            'correlation': np.corrcoef(...)[0, 1]
        }
    return results
```

## Parallelization

```python
from multiprocessing import Pool

def parallel_monte_carlo(model, n_iterations, n_workers=4, seed=42):
    chunk_size = n_iterations // n_workers
    seeds = [seed + i for i in range(n_workers)]

    with Pool(n_workers) as pool:
        results = pool.starmap(run_chunk, [(model, chunk_size, s) for s in seeds])

    return np.concatenate(results)
```

## Output Report Template

```markdown
## Simulation Results

### Configuration
- Model: [name]
- Iterations: [N]
- Seed: [value]

### Statistics
- Mean: [value] ± [std]
- 95% CI: [[low], [high]]
- Min/Max: [min] / [max]

### Convergence
[Plot of running mean vs iterations]
```
