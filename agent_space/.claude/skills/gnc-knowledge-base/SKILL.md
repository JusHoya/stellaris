---
name: gnc-knowledge-base
description: "Reference GNC terminology, coordinate systems, and aerospace physics. Use when ensuring technical accuracy in spacecraft discussions."
---

# GNC Knowledge Base

Reference framework for Guidance, Navigation, and Control (GNC) terminology, coordinate systems, and physics.

## Purpose

This skill serves as the "Physics Engine" for precise aerospace terminology. It ensures technical accuracy when discussing orbital mechanics or flight dynamics.

## Coordinate Systems

| Frame | Description | Use Case |
|-------|-------------|----------|
| ECI | Earth-Centered Inertial (Fixed stars) | Orbital propagation |
| ECEF | Earth-Centered Earth-Fixed (Rotates) | Ground tracks |
| LVLH | Local Vertical Local Horizontal | Proximity ops |
| J2000 | Epoch reference frame | Orbital elements |

## Terminology Standards

Replace colloquialisms with GNC precision:
- "The satellite turns" → "The spacecraft executes a slew maneuver"
- "speed" → "velocity vector"
- "going around Earth" → "completing an orbital revolution"

## Key Concepts

### Orbital Mechanics
- Hohmann transfer: Two-impulse minimum energy transfer
- Lambert problem: Determine trajectory given two positions and time
- Porkchop plots: Launch window visualization

### Attitude Control
- Quaternions preferred over Euler angles (no gimbal lock)
- Slew rate limits based on reaction wheel capacity
- Star tracker + IMU sensor fusion

### Navigation
- GPS for LEO, Deep Space Network for beyond GEO
- Autonomous navigation using optical measurements
- State estimation via Extended Kalman Filter

## Output Template

```markdown
## GNC Audit
- Correction: [term fixed]
- Context Added: [physics clarification]
- Frame Reference: [coordinate system specified]
```
