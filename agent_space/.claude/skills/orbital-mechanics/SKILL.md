---
name: orbital-mechanics
description: "Calculate orbital transfers, trajectories, and astrodynamics. Use when designing orbits or solving the Lambert problem."
---

# Orbital Mechanics & Trajectory Design

Trajectory design, orbital transfers, and astrodynamics calculations.

## Core Equations

### Two-Body Problem
```
a = -μ/r³ × r
```
Where μ = GM (gravitational parameter)

### Vis-viva Equation
```
v² = μ(2/r - 1/a)
```

### Orbital Period
```
T = 2π√(a³/μ)
```

## Transfer Types

### Hohmann Transfer
- Minimum energy two-impulse transfer
- ΔV₁ at periapsis, ΔV₂ at apoapsis
- Transfer time = T_transfer/2

### Bi-elliptic Transfer
- Three impulses, can be more efficient for large radius ratios
- r_final/r_initial > 11.94 for advantage over Hohmann

### Lambert Problem
- Given: r₁, r₂, Δt
- Find: v₁, v₂ (velocity vectors)
- Used for rendezvous and interplanetary trajectories

## Perturbations

| Perturbation | Effect | Mitigation |
|--------------|--------|------------|
| J2 (Earth oblateness) | RAAN precession, argument of perigee drift | Include in propagator |
| Atmospheric drag | Semi-major axis decay | Stationkeeping maneuvers |
| Solar radiation pressure | Eccentricity oscillation | Sail management |
| Third body (Moon, Sun) | Long-period oscillations | Include in high-fidelity sims |

## Common Orbits

| Orbit | Altitude | Period | Use |
|-------|----------|--------|-----|
| LEO | 200-2000 km | 90-127 min | Earth observation, ISS |
| MEO | 2000-35786 km | 2-24 hrs | GPS, navigation |
| GEO | 35786 km | 24 hrs | Communications |
| SSO | ~600-800 km | ~100 min | Earth observation |

## Tools

- GMAT (open source)
- STK (commercial)
- Orekit (Java library)
- Poliastro (Python library)
