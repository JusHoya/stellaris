---
name: spacecraft-dynamics
description: "Simulate 6-DOF spacecraft dynamics with quaternion kinematics. Use when building flight dynamics models."
---

# Spacecraft 6-DOF Dynamics

Six degree of freedom simulation and flight dynamics.

## Equations of Motion

### Translational (Inertial Frame)
```
m × a = F_gravity + F_thrust + F_drag + F_srp
```

### Rotational (Body Frame)
```
I × ω̇ + ω × (I × ω) = τ_external
```

Where:
- I = inertia tensor
- ω = angular velocity vector
- τ = external torques

## Quaternion Kinematics

### Quaternion Derivative
```
q̇ = 0.5 × Ω(ω) × q
```

Where Ω(ω) is the omega matrix.

### Advantages over Euler
- No gimbal lock
- Computationally efficient
- Smooth interpolation (SLERP)

## Simulation Architecture

```
┌─────────────────────────────────────┐
│           Environment Model         │
│  (Gravity, Atmosphere, Solar, J2)   │
└─────────────┬───────────────────────┘
              │
              ▼
┌─────────────────────────────────────┐
│         Dynamics Propagator         │
│    (RK4, RK45, Dormand-Prince)      │
└─────────────┬───────────────────────┘
              │
              ▼
┌─────────────────────────────────────┐
│          GNC Subsystem              │
│  (Navigation, Guidance, Control)    │
└─────────────┬───────────────────────┘
              │
              ▼
┌─────────────────────────────────────┐
│         Actuator Models             │
│  (Thrusters, Wheels, Magnetorquers) │
└─────────────────────────────────────┘
```

## Key Considerations

### Numerical Integration
- RK4: 4th order, fixed step, simple
- RK45: Adaptive step, error control
- Symplectic: Energy-preserving for long sims

### Frame Transformations
- Inertial to body: Direction cosine matrix or quaternion
- LVLH to inertial: Orbital elements based
- ECEF to ECI: Sidereal time rotation

### Flexible Body Effects
- Appendage dynamics (solar arrays, antennas)
- Fuel slosh
- Structural modes
