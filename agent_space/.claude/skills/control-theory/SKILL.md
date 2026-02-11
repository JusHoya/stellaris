---
name: control-theory
description: "Design control systems with PID, LQR, and Kalman filtering. Use when implementing feedback controllers or state estimators."
---

# Control Theory & Optimization

Control system design, state estimation, and optimization methods.

## Classical Control

### PID Controller
```
u(t) = Kp×e(t) + Ki×∫e(τ)dτ + Kd×de/dt
```

### Tuning Methods
- Ziegler-Nichols: Find ultimate gain and period
- Cohen-Coon: First-order plus dead time
- Loop shaping: Frequency domain design

### Stability
- Routh-Hurwitz: Polynomial coefficient test
- Bode plots: Gain/phase margins
- Nyquist: Encirclement criterion

## Modern Control

### State Space
```
ẋ = Ax + Bu
y = Cx + Du
```

### LQR (Linear Quadratic Regulator)
```
J = ∫(x'Qx + u'Ru)dt
K = R⁻¹B'P (P from Riccati equation)
```

### LQG (LQR + Kalman Filter)
- Separation principle
- Optimal estimation + optimal control

## State Estimation

### Kalman Filter
```
Predict:
  x̂⁻ = Ax̂ + Bu
  P⁻ = APA' + Q

Update:
  K = P⁻H'(HP⁻H' + R)⁻¹
  x̂ = x̂⁻ + K(z - Hx̂⁻)
  P = (I - KH)P⁻
```

### Extended Kalman Filter (EKF)
- Linearize about current estimate
- Used for nonlinear systems

### Unscented Kalman Filter (UKF)
- Sigma points for better nonlinear handling
- No Jacobian calculation needed

## Spacecraft-Specific

### Attitude Control
- Reaction wheels: High precision, limited torque
- Magnetorquers: No consumables, LEO only
- Thrusters: Large torques, uses propellant

### Momentum Management
- Reaction wheel desaturation
- CMG singularity avoidance
- Bias momentum systems
