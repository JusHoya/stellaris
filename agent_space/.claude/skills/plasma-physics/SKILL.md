---
name: plasma-physics
description: "Reference MHD equations, plasma stability, and confinement physics. Use when working with fusion plasma problems."
---

# Plasma Physics & MHD

Magnetohydrodynamics, plasma stability, and fusion physics.

## Plasma Parameters

### Debye Length
```
λ_D = √(ε₀kT / nₑe²)
```

### Plasma Frequency
```
ω_p = √(nₑe² / ε₀mₑ)
```

### Plasma Beta
```
β = 2μ₀nkT / B²
```
Ratio of thermal to magnetic pressure.

## MHD Equations

### Ideal MHD
```
∂ρ/∂t + ∇·(ρv) = 0                    (Continuity)
ρ(∂v/∂t + v·∇v) = -∇p + J×B           (Momentum)
∂B/∂t = ∇×(v×B)                        (Induction)
∇×B = μ₀J                              (Ampere)
```

### Resistive MHD
Adds η∇²B term for resistive diffusion.

## Stability

### MHD Instabilities
| Mode | Description | Mitigation |
|------|-------------|------------|
| Kink | Current-driven, helical | q > 1 at edge |
| Sausage | Radial oscillation | β limit |
| Tearing | Magnetic islands | ECCD |
| Ballooning | Pressure-driven | Shape optimization |

### Lawson Criterion
```
n·τ_E·T > 3×10²¹ keV·s/m³
```
Minimum for fusion ignition.

## Confinement

### Tokamak
- Toroidal + poloidal fields
- Plasma current for stability
- Limited by disruptions

### Stellarator
- External coils only
- Steady-state capable
- Complex geometry

## Key Diagnostics

| Diagnostic | Measures |
|------------|----------|
| Thomson Scattering | nₑ, Tₑ |
| Interferometry | Line-integrated nₑ |
| ECE | Tₑ profile |
| MSE | Current profile |
