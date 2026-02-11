---
name: fusion-reactor-design
description: "Size tokamaks and stellarators with magnet and blanket engineering. Use when designing fusion power plants."
---

# Fusion Reactor Design

Tokamak and stellarator sizing, magnet systems, and power plant engineering.

## Tokamak Parameters

### Geometry
- Major radius (R): Distance from axis to plasma center
- Minor radius (a): Plasma half-width
- Aspect ratio (A = R/a): Typically 2.5-4

### Magnetic Fields
- Toroidal field (B_t): 4-12 Tesla
- Poloidal field (B_p): ~1 Tesla
- Safety factor q(a) > 2 for stability

### Plasma Current
```
I_p ≈ 5 × a² × B_p / μ₀ × κ
```
Where κ is elongation.

## Power Balance

### Fusion Power
```
P_fus = n² × <σv> × E_fus × V
```

### Q Factor
```
Q = P_fus / P_heating
```
- Q = 1: Scientific breakeven
- Q = ∞: Ignition

### Power Plant Efficiency
```
P_electric = η_th × (P_fus × 0.8 + P_heating) - P_recirculating
```

## Key Components

### Superconducting Magnets
| Material | T_c | B_max | Use |
|----------|-----|-------|-----|
| NbTi | 9 K | 8 T | Early machines |
| Nb3Sn | 18 K | 15 T | ITER |
| REBCO | 90 K | 20+ T | Compact devices |

### First Wall
- Neutron flux: ~1 MW/m²
- Materials: Tungsten, RAFM steel
- Lifetime: 5-10 dpa/year

### Blanket
- Tritium breeding ratio > 1.0
- Li-based: Li₄SiO₄, LiPb, Li₂TiO₃
- Neutron multiplication: Be, Pb

## Design Process

1. Set Q and P_electric targets
2. Size plasma (n, T, τ_E requirements)
3. Size magnets for β limit
4. Design blanket for TBR > 1
5. Calculate neutron shielding
6. Size power conversion system
