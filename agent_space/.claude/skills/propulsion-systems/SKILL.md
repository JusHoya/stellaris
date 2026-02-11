---
name: propulsion-systems
description: "Design rocket engines, calculate Isp, and evaluate propulsion trades. Use when sizing propulsion systems."
---

# Propulsion Systems

Rocket engine design, Isp calculations, and propulsion trade studies.

## Key Metrics

### Specific Impulse (Isp)
```
Isp = F / (ṁ × g₀)
```
Units: seconds

### Thrust
```
F = ṁ × Ve + (Pe - Pa) × Ae
```

### Tsiolkovsky Rocket Equation
```
Δv = Isp × g₀ × ln(m₀/mf)
```

## Engine Types

### Chemical

| Type | Isp (s) | Thrust | Use Case |
|------|---------|--------|----------|
| Solid | 250-280 | High | Boosters |
| Bipropellant | 300-450 | High | Main stages |
| Monopropellant | 200-250 | Low | RCS |

### Electric

| Type | Isp (s) | Thrust | Power |
|------|---------|--------|-------|
| Hall Effect | 1500-3000 | mN | kW |
| Ion | 3000-5000 | mN | kW |
| Pulsed Plasma | 1000-2000 | μN | W |

### Advanced

| Type | Theoretical Isp | Status |
|------|-----------------|--------|
| Nuclear Thermal | 900-1000 s | Demonstrated |
| Nuclear Electric | 5000+ s | In development |
| Fusion | 10,000+ s | Theoretical |

## Propellant Combinations

| Oxidizer | Fuel | Isp | Notes |
|----------|------|-----|-------|
| LOX | LH2 | 450 s | Highest Isp, low density |
| LOX | RP-1 | 350 s | Dense, storable |
| N2O4 | UDMH | 320 s | Hypergolic, toxic |
| LOX | Methane | 360 s | ISRU potential |

## Nozzle Design

- De Laval nozzle for supersonic expansion
- Expansion ratio (ε = Ae/At) optimized for ambient pressure
- Bell nozzles: 80% of ideal length, 99% efficiency
