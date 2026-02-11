---
name: optimizer-toolbox
description: "Apply numerical optimization with SciPy and evolutionary algorithms. Use when finding minima of objective functions."
---

# Optimizer Toolbox

Numerical optimization algorithms and patterns.

## SciPy Minimize

### Unconstrained
```python
from scipy.optimize import minimize

def objective(x):
    return (x[0] - 1)**2 + (x[1] - 2)**2

result = minimize(objective, x0=[0, 0], method='BFGS')
print(f"Optimal: {result.x}, Value: {result.fun}")
```

### Constrained
```python
constraints = [
    {'type': 'eq', 'fun': lambda x: x[0] + x[1] - 5},  # Equality
    {'type': 'ineq', 'fun': lambda x: x[0] - 1}         # x[0] >= 1
]
bounds = [(0, 10), (0, 10)]

result = minimize(objective, x0=[2, 3], method='SLSQP',
                  bounds=bounds, constraints=constraints)
```

## Evolutionary Optimization

### Differential Evolution
```python
from scipy.optimize import differential_evolution

bounds = [(0, 10), (0, 10)]
result = differential_evolution(objective, bounds, seed=42)
```

### Parameters
- `popsize`: Population size multiplier
- `mutation`: (0.5, 1) typical
- `recombination`: 0.7 typical
- `maxiter`: Maximum generations

## Multi-Objective

### NSGA-II (pymoo)
```python
from pymoo.algorithms.moo.nsga2 import NSGA2
from pymoo.optimize import minimize
from pymoo.problems import get_problem

problem = get_problem("zdt1")
algorithm = NSGA2(pop_size=100)
res = minimize(problem, algorithm, ('n_gen', 200), seed=42)
```

## Global vs Local

| Method | Type | Use Case |
|--------|------|----------|
| BFGS | Local, gradient | Smooth, convex |
| L-BFGS-B | Local, bounded | Large-scale, bounded |
| SLSQP | Local, constrained | General constrained |
| Differential Evolution | Global, derivative-free | Non-convex, noisy |
| Basin Hopping | Global + local | Multiple minima |
| CMA-ES | Global, evolutionary | Black-box |

## Convergence Checking

```python
def check_convergence(history, tolerance=1e-6, window=10):
    """Check if optimization has converged."""
    if len(history) < window:
        return False
    recent = history[-window:]
    return np.std(recent) < tolerance
```

## Output Template

```markdown
## Optimization Result

### Method
[Algorithm name]

### Solution
- x* = [values]
- f(x*) = [value]

### Convergence
- Iterations: [N]
- Converged: [Yes/No]
- Constraint violation: [value]

### Performance
- Function evaluations: [N]
- Gradient evaluations: [N]
```
