# Add transient thermal analysis capability
_Exported on 11/9/2025 at 15:16:56 CST from Cursor (2.0.69)_

---

**User**

Lets start the next step in our future work section by adding the capability to perform transient thermal analysis for startup/shutdown modeling

---

**Cursor**


Reviewing the README to understand the current state and future work section.



Reviewing the current implementation to understand the structure before adding transient thermal analysis for startup/shutdown modeling.



Checking material properties to see what's available for transient analysis:



Material properties include specific heat capacity and density, which are needed for transient analysis. Implementation plan for transient thermal analysis for startup/shutdown modeling:

## Implementation Plan for Transient Thermal Analysis

### 1. C++ Backend Changes

#### Add to `thermal_analysis.h`:

```cpp
// Add after ThermalResult struct (around line 24)

/**
 * @brief Structure to hold transient thermal analysis results
 */
struct TransientResult {
    std::vector<double> time_points;              // Time points (seconds)
    std::vector<std::vector<double>> temperature_history;  // Temperature profiles at each time step
    std::vector<double> max_temperature_history;  // Maximum temperature vs time
    std::vector<double> back_surface_temp_history;  // Back surface temperature vs time
    double final_time;                            // Final simulation time
    int time_steps;                               // Number of time steps
    bool converged;                               // Whether simulation completed successfully
    
    TransientResult() : final_time(0.0), time_steps(0), converged(false) {}
};

// Add to ThermalAnalyzer class (around line 150, before closing brace)

    /**
     * @brief Perform transient thermal analysis (startup/shutdown)
     * @param initial_temp Initial temperature profile (°C) or uniform initial temperature
     * @param heat_flux_func Function returning heat flux at time t (W/m²)
     * @param coolant_temp_func Function returning coolant temperature at time t (°C)
     * @param total_time Total simulation time (seconds)
     * @param dt Time step (seconds), if <= 0, will be auto-calculated
     * @param n_spatial_points Number of spatial points in wall
     * @return TransientResult containing temperature history
     */
    TransientResult analyze_transient(
        const std::vector<double>& initial_temp,
        std::function<double(double)> heat_flux_func,
        std::function<double(double)> coolant_temp_func,
        double total_time,
        double dt = 0.0,
        int n_spatial_points = 100
    );
    
    /**
     * @brief Perform transient analysis with constant boundary conditions
     * Convenience method for startup/shutdown with step changes
     * @param initial_temp Initial uniform temperature (°C)
     * @param heat_flux Final heat flux (W/m²)
     * @param coolant_temp Coolant temperature (°C)
     * @param total_time Total simulation time (seconds)
     * @param dt Time step (seconds), if <= 0, will be auto-calculated
     * @param n_spatial_points Number of spatial points
     * @return TransientResult containing temperature history
     */
    TransientResult analyze_startup(
        double initial_temp,
        double heat_flux,
        double coolant_temp,
        double total_time,
        double dt = 0.0,
        int n_spatial_points = 100
    );
    
    /**
     * @brief Perform shutdown analysis (heat flux goes to zero)
     * @param initial_temp Initial uniform temperature (°C)
     * @param coolant_temp Coolant temperature (°C)
     * @param total_time Total simulation time (seconds)
     * @param dt Time step (seconds), if <= 0, will be auto-calculated
     * @param n_spatial_points Number of spatial points
     * @return TransientResult containing temperature history
     */
    TransientResult analyze_shutdown(
        double initial_temp,
        double coolant_temp,
        double total_time,
        double dt = 0.0,
        int n_spatial_points = 100
    );

private:
    /**
     * @brief Calculate stable time step for explicit method
     * Uses CFL condition: dt < 0.5 * dx² / α_max
     * @param dx Spatial step size
     * @param T_profile Current temperature profile (Kelvin)
     * @return Stable time step (seconds)
     */
    double calculate_stable_timestep(double dx, const std::vector<double>& T_profile) const;
    
    /**
     * @brief Solve one time step using explicit finite difference
     * @param T_old Temperature profile at previous time (Kelvin)
     * @param heat_flux Current heat flux (W/m²)
     * @param coolant_temp Current coolant temperature (Kelvin)
     * @param dt Time step (seconds)
     * @param dx Spatial step size (meters)
     * @return New temperature profile (Kelvin)
     */
    std::vector<double> solve_timestep_explicit(
        const std::vector<double>& T_old,
        double heat_flux,
        double coolant_temp,
        double dt,
        double dx
    );
```

#### Add to `thermal_analysis.cpp`:

```cpp
// Add after existing methods, before closing brace

double ThermalAnalyzer::calculate_stable_timestep(double dx, const std::vector<double>& T_profile) const {
    // Find maximum thermal diffusivity in current temperature profile
    double alpha_max = 0.0;
    
    for (double T_K : T_profile) {
        double alpha = material_.thermal_diffusivity(T_K);
        if (alpha > alpha_max) {
            alpha_max = alpha;
        }
    }
    
    // If material doesn't have cp/rho, use a conservative estimate
    if (alpha_max <= 0.0) {
        // Fallback: estimate from constant properties
        double k = material_.get_constant_conductivity();
        double rho = material_.has_density() ? material_.get_constant_density() : 19300.0;
        double cp = material_.has_specific_heat() ? material_.get_constant_specific_heat() : 130.0;
        alpha_max = k / (rho * cp);
    }
    
    // CFL condition for stability: dt < 0.5 * dx² / α
    // Use safety factor of 0.4 for stability
    double dt_stable = 0.4 * dx * dx / alpha_max;
    
    return dt_stable;
}

std::vector<double> ThermalAnalyzer::solve_timestep_explicit(
    const std::vector<double>& T_old,
    double heat_flux,
    double coolant_temp,
    double dt,
    double dx) {
    
    int n = static_cast<int>(T_old.size());
    std::vector<double> T_new(n);
    
    // Boundary condition at back surface (coolant interface)
    // q" = h * (T_back - T_coolant)
    // Rearranged: T_back = T_coolant + q" / h
    // But we need to account for heat conduction from interior
    double T_coolant_K = coolant_temp + 273.15;
    
    // For explicit method, use energy balance at boundary
    // Simplified: T_back = T_coolant + (heat_flux / h)
    // More accurate: solve with conduction from interior
    if (n > 1) {
        double T_interior = T_old[1];
        double k_avg = (material_.thermal_conductivity(T_old[0]) + 
                       material_.thermal_conductivity(T_interior)) / 2.0;
        
        // Energy balance: heat flux from plasma = conduction + convection
        // q" = k * (T_back - T_interior) / dx + h * (T_back - T_coolant)
        // Solving for T_back:
        double k_dx = k_avg / dx;
        T_new[0] = (k_dx * T_interior + h_ * T_coolant_K + heat_flux) / (k_dx + h_);
    } else {
        T_new[0] = T_coolant_K + (heat_flux / h_);
    }
    
    // Interior points: explicit finite difference
    // ρcp * ∂T/∂t = k * ∂²T/∂x²
    // T_new[i] = T_old[i] + (dt / (ρcp)) * (k * (T_old[i+1] - 2*T_old[i] + T_old[i-1]) / dx²)
    
    for (int i = 1; i < n - 1; ++i) {
        double T_i = T_old[i];
        double T_i_prev = T_old[i-1];
        double T_i_next = T_old[i+1];
        
        // Get material properties at current temperature
        double rho = material_.has_density() ? material_.density(T_i) : material_.get_constant_density();
        double cp = material_.has_specific_heat() ? material_.specific_heat(T_i) : material_.get_constant_specific_heat();
        double k = material_.thermal_conductivity(T_i);
        
        // Thermal diffusivity
        double alpha = k / (rho * cp);
        
        // Explicit finite difference: forward Euler
        double d2T_dx2 = (T_i_next - 2.0 * T_i + T_i_prev) / (dx * dx);
        T_new[i] = T_i + alpha * dt * d2T_dx2;
    }
    
    // Boundary condition at front surface (plasma-facing)
    // Heat flux boundary condition: q" = -k * ∂T/∂x
    if (n > 1) {
        int i = n - 1;
        double T_i = T_old[i];
        double T_i_prev = T_old[i-1];
        
        double rho = material_.has_density() ? material_.density(T_i) : material_.get_constant_density();
        double cp = material_.has_specific_heat() ? material_.specific_heat(T_i) : material_.get_constant_specific_heat();
        double k = material_.thermal_conductivity(T_i);
        
        double alpha = k / (rho * cp);
        
        // Heat flux boundary: q" = -k * (T_front - T_prev) / dx
        // Rearranged: T_front = T_prev - (q" * dx) / k
        // But we need to account for time evolution
        double T_flux = T_i_prev - (heat_flux * dx) / k;
        
        // Update with diffusion from interior
        double d2T_dx2 = (T_flux - 2.0 * T_i + T_i_prev) / (dx * dx);
        T_new[i] = T_i + alpha * dt * d2T_dx2;
        
        // Enforce heat flux boundary condition
        double k_new = material_.thermal_conductivity(T_new[i]);
        T_new[i] = T_i_prev - (heat_flux * dx) / k_new;
    }
    
    return T_new;
}

TransientResult ThermalAnalyzer::analyze_transient(
    const std::vector<double>& initial_temp,
    std::function<double(double)> heat_flux_func,
    std::function<double(double)> coolant_temp_func,
    double total_time,
    double dt,
    int n_spatial_points) {
    
    TransientResult result;
    result.final_time = total_time;
    
    // Convert initial temperature to Kelvin
    std::vector<double> T_current(n_spatial_points);
    if (initial_temp.size() == 1) {
        // Uniform initial temperature
        double T_init_K = initial_temp[0] + 273.15;
        std::fill(T_current.begin(), T_current.end(), T_init_K);
    } else if (initial_temp.size() == n_spatial_points) {
        // Provided profile
        for (int i = 0; i < n_spatial_points; ++i) {
            T_current[i] = initial_temp[i] + 273.15;
        }
    } else {
        throw std::invalid_argument("Initial temperature must be uniform (size 1) or match n_spatial_points");
    }
    
    double dx = thickness_ / (n_spatial_points - 1);
    
    // Calculate time step if not provided
    if (dt <= 0.0) {
        dt = calculate_stable_timestep(dx, T_current);
        // Use smaller time step for better accuracy
        dt *= 0.5;
    }
    
    // Time stepping
    double t = 0.0;
    int step = 0;
    const int save_interval = std::max(1, static_cast<int>(total_time / (dt * 1000)));  // Save ~1000 points
    
    while (t < total_time) {
        // Get current boundary conditions
        double heat_flux = heat_flux_func(t);
        double coolant_temp = coolant_temp_func(t);
        
        // Solve one time step
        T_current = solve_timestep_explicit(T_current, heat_flux, coolant_temp, dt, dx);
        
        // Save results periodically
        if (step % save_interval == 0 || t + dt >= total_time) {
            result.time_points.push_back(t);
            
            // Convert to Celsius and store
            std::vector<double> T_profile_C(n_spatial_points);
            for (int i = 0; i < n_spatial_points; ++i) {
                T_profile_C[i] = T_current[i] - 273.15;
            }
            result.temperature_history.push_back(T_profile_C);
            result.max_temperature_history.push_back(T_profile_C.back());
            result.back_surface_temp_history.push_back(T_profile_C[0]);
        }
        
        t += dt;
        step++;
        
        // Safety check
        if (step > 1000000) {
            break;  // Prevent infinite loops
        }
    }
    
    result.time_steps = step;
    result.converged = (t >= total_time);
    
    return result;
}

TransientResult ThermalAnalyzer::analyze_startup(
    double initial_temp,
    double heat_flux,
    double coolant_temp,
    double total_time,
    double dt,
    int n_spatial_points) {
    
    // Create step function: heat flux ramps from 0 to final value
    auto heat_flux_func = [heat_flux, total_time](double t) -> double {
        // Linear ramp over first 10% of time, then constant
        double ramp_time = total_time * 0.1;
        if (t < ramp_time) {
            return heat_flux * (t / ramp_time);
        }
        return heat_flux;
    };
    
    auto coolant_temp_func = [coolant_temp](double t) -> double {
        return coolant_temp;
    };
    
    return analyze_transient(
        {initial_temp},
        heat_flux_func,
        coolant_temp_func,
        total_time,
        dt,
        n_spatial_points
    );
}

TransientResult ThermalAnalyzer::analyze_shutdown(
    double initial_temp,
    double coolant_temp,
    double total_time,
    double dt,
    int n_spatial_points) {
    
    // Heat flux goes to zero
    auto heat_flux_func = [](double t) -> double {
        return 0.0;
    };
    
    auto coolant_temp_func = [coolant_temp](double t) -> double {
        return coolant_temp;
    };
    
    return analyze_transient(
        {initial_temp},
        heat_flux_func,
        coolant_temp_func,
        total_time,
        dt,
        n_spatial_points
    );
}
```

### 2. Python Bindings (`bindings.cpp`)

Add after existing bindings:

```cpp
// Add after existing ThermalResult bindings

// TransientResult bindings
py::class_<TransientResult>(m, "TransientResult")
    .def(py::init<>())
    .def_readwrite("time_points", &TransientResult::time_points)
    .def_readwrite("temperature_history", &TransientResult::temperature_history)
    .def_readwrite("max_temperature_history", &TransientResult::max_temperature_history)
    .def_readwrite("back_surface_temp_history", &TransientResult::back_surface_temp_history)
    .def_readwrite("final_time", &TransientResult::final_time)
    .def_readwrite("time_steps", &TransientResult::time_steps)
    .def_readwrite("converged", &TransientResult::converged);

// Add transient methods to ThermalAnalyzer bindings (find existing ThermalAnalyzer binding)
.def("analyze_transient", &ThermalAnalyzer::analyze_transient,
     "Perform transient thermal analysis",
     py::arg("initial_temp"),
     py::arg("heat_flux_func"),
     py::arg("coolant_temp_func"),
     py::arg("total_time"),
     py::arg("dt") = 0.0,
     py::arg("n_spatial_points") = 100)
.def("analyze_startup", &ThermalAnalyzer::analyze_startup,
     "Perform startup analysis",
     py::arg("initial_temp"),
     py::arg("heat_flux"),
     py::arg("coolant_temp"),
     py::arg("total_time"),
     py::arg("dt") = 0.0,
     py::arg("n_spatial_points") = 100)
.def("analyze_shutdown", &ThermalAnalyzer::analyze_shutdown,
     "Perform shutdown analysis",
     py::arg("initial_temp"),
     py::arg("coolant_temp"),
     py::arg("total_time"),
     py::arg("dt") = 0.0,
     py::arg("n_spatial_points") = 100);
```

### 3. Python Interface Updates (`thermal_analysis.py`)

Add to `ThermalAnalysis` class:

```python
def run_transient_analysis(self, initial_temp, heat_flux_func, coolant_temp_func,
                          total_time, dt=0.0, n_spatial_points=100):
    """
    Run transient thermal analysis with time-varying boundary conditions.
    
    Args:
        initial_temp: Initial temperature (°C) - can be float (uniform) or array (profile)
        heat_flux_func: Function heat_flux(t) returning heat flux at time t (W/m²)
        coolant_temp_func: Function coolant_temp(t) returning coolant temp at time t (°C)
        total_time: Total simulation time (seconds)
        dt: Time step (seconds), auto-calculated if <= 0
        n_spatial_points: Number of spatial points in wall
    
    Returns:
        TransientResult object
    """
    # Convert Python functions to C++ std::function
    import thermal_analysis_py
    
    # Wrap Python functions
    def wrapped_heat_flux(t):
        return float(heat_flux_func(t))
    
    def wrapped_coolant_temp(t):
        return float(coolant_temp_func(t))
    
    # Convert initial_temp to list if needed
    if isinstance(initial_temp, (int, float)):
        initial_temp = [float(initial_temp)]
    else:
        initial_temp = [float(x) for x in initial_temp]
    
    cpp_result = self.analyzer.analyze_transient(
        initial_temp,
        wrapped_heat_flux,
        wrapped_coolant_temp,
        total_time,
        dt,
        n_spatial_points
    )
    
    return TransientResult(cpp_result)

def run_startup(self, initial_temp, heat_flux, coolant_temp, 
                total_time, dt=0.0, n_spatial_points=100):
    """
    Run startup analysis (heat flux ramps from 0 to final value).
    
    Args:
        initial_temp: Initial uniform temperature (°C)
        heat_flux: Final heat flux (W/m²)
        coolant_temp: Coolant temperature (°C)
        total_time: Total simulation time (seconds)
        dt: Time step (seconds), auto-calculated if <= 0
        n_spatial_points: Number of spatial points
    
    Returns:
        TransientResult object
    """
    cpp_result = self.analyzer.analyze_startup(
        float(initial_temp),
        float(heat_flux),
        float(coolant_temp),
        total_time,
        dt,
        n_spatial_points
    )
    return TransientResult(cpp_result)

def run_shutdown(self, initial_temp, coolant_temp, 
                total_time, dt=0.0, n_spatial_points=100):
    """
    Run shutdown analysis (heat flux goes to zero).
    
    Args:
        initial_temp: Initial uniform temperature (°C)
        coolant_temp: Coolant temperature (°C)
        total_time: Total simulation time (seconds)
        dt: Time step (seconds), auto-calculated if <= 0
        n_spatial_points: Number of spatial points
    
    Returns:
        TransientResult object
    """
    cpp_result = self.analyzer.analyze_shutdown(
        float(initial_temp),
        float(coolant_temp),
        total_time,
        dt,
        n_spatial_points
    )
    return TransientResult(cpp_result)

# Add TransientResult wrapper class (add before ThermalAnalysis class)
class TransientResult:
    """Wrapper for C++ TransientResult with additional Python methods."""
    
    def __init__(self, cpp_result):
        self.time_points = np.array(cpp_result.time_points)
        self.temperature_history = [np.array(profile) for profile in cpp_result.temperature_history]
        self.max_temperature_history = np.array(cpp_result.max_temperature_history)
        self.back_surface_temp_history = np.array(cpp_result.back_surface_temp_history)
        self.final_time = cpp_result.final_time
        self.time_steps = cpp_result.time_steps
        self.converged = cpp_result.converged
        self._cpp_result = cpp_result
    
    def __repr__(self):
        return (f"TransientResult(time_points={len(self.time_points)}, "
                f"final_time={self.final_time:.2f}s, converged={self.converged})")
    
    def get_temperature_at_time(self, t):
        """Get temperature profile at specific time (interpolated)."""
        if len(self.time_points) == 0:
            return None
        
        # Find closest time point
        idx = np.argmin(np.abs(self.time_points - t))
        return self.temperature_history[idx]
    
    def to_dict(self):
        """Convert to dictionary for easy serialization."""
        return {
            'time_points': self.time_points.tolist(),
            'temperature_history': [profile.tolist() for profile in self.temperature_history],
            'max_temperature_history': self.max_temperature_history.tolist(),
            'back_surface_temp_history': self.back_surface_temp_history.tolist(),
            'final_time': self.final_time,
            'time_steps': self.time_steps,
            'converged': self.converged
        }
```

### 4. README Updates

Add to the Future Work section (around line 710):

```markdown
## Future Work

- [X] Implement temperature-dependent material properties
- [X] Add transient thermal analysis for startup/shutdown
- [ ] Include neutron damage modeling
```

Add a new section after "Temperature Dependancy Implementation Phases":

```markdown
## Transient Thermal Analysis (Startup/Shutdown)

### Overview

The system now supports transient thermal analysis for modeling reactor startup and shutdown scenarios. This capability solves the time-dependent heat equation:

```
ρcp * ∂T/∂t = k * ∂²T/∂x²
```

### Features

- **Time-stepping solver**: Explicit finite difference method with automatic time step calculation
- **Time-varying boundary conditions**: Support for time-dependent heat flux and coolant temperature
- **Startup modeling**: Heat flux ramps from zero to operating value
- **Shutdown modeling**: Heat flux goes to zero, wall cools down
- **Temperature history**: Full temperature profile evolution over time

### Usage

**Startup Analysis:**
```python
from calculations.python.thermal_analysis import ThermalAnalysis, MaterialLibrary

# Load material with extended properties (cp, rho)
library = MaterialLibrary()
tungsten = library.load_from_json('tungsten_properties.json', 'tungsten')
analyzer = ThermalAnalysis(material=tungsten, use_temp_dependent=True)

# Run startup: initial temp 300°C, ramp to 10 MW/m² over 100 seconds
result = analyzer.run_startup(
    initial_temp=300.0,
    heat_flux=10e6,
    coolant_temp=300.0,
    total_time=100.0  # seconds
)

# Plot temperature evolution
import matplotlib.pyplot as plt
plt.plot(result.time_points, result.max_temperature_history)
plt.xlabel('Time (s)')
plt.ylabel('Max Temperature (°C)')
plt.title('Startup Temperature Evolution')
plt.show()
```

**Shutdown Analysis:**
```python
# Run shutdown: start from steady-state, cool down
result = analyzer.run_shutdown(
    initial_temp=2450.0,  # Steady-state max temperature
    coolant_temp=300.0,
    total_time=200.0  # seconds
)
```

**Custom Transient Analysis:**
```python
# Define time-varying boundary conditions
def heat_flux_profile(t):
    if t < 50:
        return 10e6 * (t / 50.0)  # Ramp up
    elif t < 150:
        return 10e6  # Steady operation
    else:
        return 10e6 * (1.0 - (t - 150) / 50.0)  # Ramp down

def coolant_temp_profile(t):
    return 300.0 + 50.0 * (1.0 - np.exp(-t / 20.0))  # Gradual warm-up

result = analyzer.run_transient_analysis(
    initial_temp=300.0,
    heat_flux_func=heat_flux_profile,
    coolant_temp_func=coolant_temp_profile,
    total_time=200.0
)
```

### Implementation Details

- **Time Step Calculation**: Automatically calculates stable time step using CFL condition
- **Spatial Discretization**: Configurable number of points (default 100)
- **Boundary Conditions**: 
  - Front surface: Heat flux boundary condition
  - Back surface: Convective cooling boundary condition
- **Material Properties**: Uses temperature-dependent k, cp, and ρ when available

### Requirements

Transient analysis requires materials with specific heat capacity and density defined. Ensure your material JSON files include these properties (Phase 4 extended properties).
```

This adds transient thermal analysis for startup/shutdown modeling. The implementation uses explicit finite difference with automatic time step calculation for stability.

Should I create a test script to demonstrate the transient analysis, or help with any specific part of the implementation?

```cpp
// Add after ThermalResult struct (around line 24)

/**
 * @brief Structure to hold transient thermal analysis results
 */
struct TransientResult {
    std::vector<double> time_points;              // Time points (seconds)
    std::vector<std::vector<double>> temperature_history;  // Temperature profiles at each time step
    std::vector<double> max_temperature_history;  // Maximum temperature vs time
    std::vector<double> back_surface_temp_history;  // Back surface temperature vs time
    double final_time;                            // Final simulation time
    int time_steps;                               // Number of time steps
    bool converged;                               // Whether simulation completed successfully
    
    TransientResult() : final_time(0.0), time_steps(0), converged(false) {}
};

// Add to ThermalAnalyzer class (around line 150, before closing brace)

    /**
     * @brief Perform transient thermal analysis (startup/shutdown)
     * @param initial_temp Initial temperature profile (°C) or uniform initial temperature
     * @param heat_flux_func Function returning heat flux at time t (W/m²)
     * @param coolant_temp_func Function returning coolant temperature at time t (°C)
     * @param total_time Total simulation time (seconds)
     * @param dt Time step (seconds), if <= 0, will be auto-calculated
     * @param n_spatial_points Number of spatial points in wall
     * @return TransientResult containing temperature history
     */
    TransientResult analyze_transient(
        const std::vector<double>& initial_temp,
        std::function<double(double)> heat_flux_func,
        std::function<double(double)> coolant_temp_func,
        double total_time,
        double dt = 0.0,
        int n_spatial_points = 100
    );
    
    /**
     * @brief Perform transient analysis with constant boundary conditions
     * Convenience method for startup/shutdown with step changes
     * @param initial_temp Initial uniform temperature (°C)
     * @param heat_flux Final heat flux (W/m²)
     * @param coolant_temp Coolant temperature (°C)
     * @param total_time Total simulation time (seconds)
     * @param dt Time step (seconds), if <= 0, will be auto-calculated
     * @param n_spatial_points Number of spatial points
     * @return TransientResult containing temperature history
     */
    TransientResult analyze_startup(
        double initial_temp,
        double heat_flux,
        double coolant_temp,
        double total_time,
        double dt = 0.0,
        int n_spatial_points = 100
    );
    
    /**
     * @brief Perform shutdown analysis (heat flux goes to zero)
     * @param initial_temp Initial uniform temperature (°C)
     * @param coolant_temp Coolant temperature (°C)
     * @param total_time Total simulation time (seconds)
     * @param dt Time step (seconds), if <= 0, will be auto-calculated
     * @param n_spatial_points Number of spatial points
     * @return TransientResult containing temperature history
     */
    TransientResult analyze_shutdown(
        double initial_temp,
        double coolant_temp,
        double total_time,
        double dt = 0.0,
        int n_spatial_points = 100
    );

private:
    /**
     * @brief Calculate stable time step for explicit method
     * Uses CFL condition: dt < 0.5 * dx² / α_max
     * @param dx Spatial step size
     * @param T_profile Current temperature profile (Kelvin)
     * @return Stable time step (seconds)
     */
    double calculate_stable_timestep(double dx, const std::vector<double>& T_profile) const;
    
    /**
     * @brief Solve one time step using explicit finite difference
     * @param T_old Temperature profile at previous time (Kelvin)
     * @param heat_flux Current heat flux (W/m²)
     * @param coolant_temp Current coolant temperature (Kelvin)
     * @param dt Time step (seconds)
     * @param dx Spatial step size (meters)
     * @return New temperature profile (Kelvin)
     */
    std::vector<double> solve_timestep_explicit(
        const std::vector<double>& T_old,
        double heat_flux,
        double coolant_temp,
        double dt,
        double dx
    );
```

```cpp
// Add after existing methods, before closing brace

double ThermalAnalyzer::calculate_stable_timestep(double dx, const std::vector<double>& T_profile) const {
    // Find maximum thermal diffusivity in current temperature profile
    double alpha_max = 0.0;
    
    for (double T_K : T_profile) {
        double alpha = material_.thermal_diffusivity(T_K);
        if (alpha > alpha_max) {
            alpha_max = alpha;
        }
    }
    
    // If material doesn't have cp/rho, use a conservative estimate
    if (alpha_max <= 0.0) {
        // Fallback: estimate from constant properties
        double k = material_.get_constant_conductivity();
        double rho = material_.has_density() ? material_.get_constant_density() : 19300.0;
        double cp = material_.has_specific_heat() ? material_.get_constant_specific_heat() : 130.0;
        alpha_max = k / (rho * cp);
    }
    
    // CFL condition for stability: dt < 0.5 * dx² / α
    // Use safety factor of 0.4 for stability
    double dt_stable = 0.4 * dx * dx / alpha_max;
    
    return dt_stable;
}

std::vector<double> ThermalAnalyzer::solve_timestep_explicit(
    const std::vector<double>& T_old,
    double heat_flux,
    double coolant_temp,
    double dt,
    double dx) {
    
    int n = static_cast<int>(T_old.size());
    std::vector<double> T_new(n);
    
    // Boundary condition at back surface (coolant interface)
    // q" = h * (T_back - T_coolant)
    // Rearranged: T_back = T_coolant + q" / h
    // But we need to account for heat conduction from interior
    double T_coolant_K = coolant_temp + 273.15;
    
    // For explicit method, use energy balance at boundary
    // Simplified: T_back = T_coolant + (heat_flux / h)
    // More accurate: solve with conduction from interior
    if (n > 1) {
        double T_interior = T_old[1];
        double k_avg = (material_.thermal_conductivity(T_old[0]) + 
                       material_.thermal_conductivity(T_interior)) / 2.0;
        
        // Energy balance: heat flux from plasma = conduction + convection
        // q" = k * (T_back - T_interior) / dx + h * (T_back - T_coolant)
        // Solving for T_back:
        double k_dx = k_avg / dx;
        T_new[0] = (k_dx * T_interior + h_ * T_coolant_K + heat_flux) / (k_dx + h_);
    } else {
        T_new[0] = T_coolant_K + (heat_flux / h_);
    }
    
    // Interior points: explicit finite difference
    // ρcp * ∂T/∂t = k * ∂²T/∂x²
    // T_new[i] = T_old[i] + (dt / (ρcp)) * (k * (T_old[i+1] - 2*T_old[i] + T_old[i-1]) / dx²)
    
    for (int i = 1; i < n - 1; ++i) {
        double T_i = T_old[i];
        double T_i_prev = T_old[i-1];
        double T_i_next = T_old[i+1];
        
        // Get material properties at current temperature
        double rho = material_.has_density() ? material_.density(T_i) : material_.get_constant_density();
        double cp = material_.has_specific_heat() ? material_.specific_heat(T_i) : material_.get_constant_specific_heat();
        double k = material_.thermal_conductivity(T_i);
        
        // Thermal diffusivity
        double alpha = k / (rho * cp);
        
        // Explicit finite difference: forward Euler
        double d2T_dx2 = (T_i_next - 2.0 * T_i + T_i_prev) / (dx * dx);
        T_new[i] = T_i + alpha * dt * d2T_dx2;
    }
    
    // Boundary condition at front surface (plasma-facing)
    // Heat flux boundary condition: q" = -k * ∂T/∂x
    if (n > 1) {
        int i = n - 1;
        double T_i = T_old[i];
        double T_i_prev = T_old[i-1];
        
        double rho = material_.has_density() ? material_.density(T_i) : material_.get_constant_density();
        double cp = material_.has_specific_heat() ? material_.specific_heat(T_i) : material_.get_constant_specific_heat();
        double k = material_.thermal_conductivity(T_i);
        
        double alpha = k / (rho * cp);
        
        // Heat flux boundary: q" = -k * (T_front - T_prev) / dx
        // Rearranged: T_front = T_prev - (q" * dx) / k
        // But we need to account for time evolution
        double T_flux = T_i_prev - (heat_flux * dx) / k;
        
        // Update with diffusion from interior
        double d2T_dx2 = (T_flux - 2.0 * T_i + T_i_prev) / (dx * dx);
        T_new[i] = T_i + alpha * dt * d2T_dx2;
        
        // Enforce heat flux boundary condition
        double k_new = material_.thermal_conductivity(T_new[i]);
        T_new[i] = T_i_prev - (heat_flux * dx) / k_new;
    }
    
    return T_new;
}

TransientResult ThermalAnalyzer::analyze_transient(
    const std::vector<double>& initial_temp,
    std::function<double(double)> heat_flux_func,
    std::function<double(double)> coolant_temp_func,
    double total_time,
    double dt,
    int n_spatial_points) {
    
    TransientResult result;
    result.final_time = total_time;
    
    // Convert initial temperature to Kelvin
    std::vector<double> T_current(n_spatial_points);
    if (initial_temp.size() == 1) {
        // Uniform initial temperature
        double T_init_K = initial_temp[0] + 273.15;
        std::fill(T_current.begin(), T_current.end(), T_init_K);
    } else if (initial_temp.size() == n_spatial_points) {
        // Provided profile
        for (int i = 0; i < n_spatial_points; ++i) {
            T_current[i] = initial_temp[i] + 273.15;
        }
    } else {
        throw std::invalid_argument("Initial temperature must be uniform (size 1) or match n_spatial_points");
    }
    
    double dx = thickness_ / (n_spatial_points - 1);
    
    // Calculate time step if not provided
    if (dt <= 0.0) {
        dt = calculate_stable_timestep(dx, T_current);
        // Use smaller time step for better accuracy
        dt *= 0.5;
    }
    
    // Time stepping
    double t = 0.0;
    int step = 0;
    const int save_interval = std::max(1, static_cast<int>(total_time / (dt * 1000)));  // Save ~1000 points
    
    while (t < total_time) {
        // Get current boundary conditions
        double heat_flux = heat_flux_func(t);
        double coolant_temp = coolant_temp_func(t);
        
        // Solve one time step
        T_current = solve_timestep_explicit(T_current, heat_flux, coolant_temp, dt, dx);
        
        // Save results periodically
        if (step % save_interval == 0 || t + dt >= total_time) {
            result.time_points.push_back(t);
            
            // Convert to Celsius and store
            std::vector<double> T_profile_C(n_spatial_points);
            for (int i = 0; i < n_spatial_points; ++i) {
                T_profile_C[i] = T_current[i] - 273.15;
            }
            result.temperature_history.push_back(T_profile_C);
            result.max_temperature_history.push_back(T_profile_C.back());
            result.back_surface_temp_history.push_back(T_profile_C[0]);
        }
        
        t += dt;
        step++;
        
        // Safety check
        if (step > 1000000) {
            break;  // Prevent infinite loops
        }
    }
    
    result.time_steps = step;
    result.converged = (t >= total_time);
    
    return result;
}

TransientResult ThermalAnalyzer::analyze_startup(
    double initial_temp,
    double heat_flux,
    double coolant_temp,
    double total_time,
    double dt,
    int n_spatial_points) {
    
    // Create step function: heat flux ramps from 0 to final value
    auto heat_flux_func = [heat_flux, total_time](double t) -> double {
        // Linear ramp over first 10% of time, then constant
        double ramp_time = total_time * 0.1;
        if (t < ramp_time) {
            return heat_flux * (t / ramp_time);
        }
        return heat_flux;
    };
    
    auto coolant_temp_func = [coolant_temp](double t) -> double {
        return coolant_temp;
    };
    
    return analyze_transient(
        {initial_temp},
        heat_flux_func,
        coolant_temp_func,
        total_time,
        dt,
        n_spatial_points
    );
}

TransientResult ThermalAnalyzer::analyze_shutdown(
    double initial_temp,
    double coolant_temp,
    double total_time,
    double dt,
    int n_spatial_points) {
    
    // Heat flux goes to zero
    auto heat_flux_func = [](double t) -> double {
        return 0.0;
    };
    
    auto coolant_temp_func = [coolant_temp](double t) -> double {
        return coolant_temp;
    };
    
    return analyze_transient(
        {initial_temp},
        heat_flux_func,
        coolant_temp_func,
        total_time,
        dt,
        n_spatial_points
    );
}
```

```cpp
// Add after existing ThermalResult bindings

// TransientResult bindings
py::class_<TransientResult>(m, "TransientResult")
    .def(py::init<>())
    .def_readwrite("time_points", &TransientResult::time_points)
    .def_readwrite("temperature_history", &TransientResult::temperature_history)
    .def_readwrite("max_temperature_history", &TransientResult::max_temperature_history)
    .def_readwrite("back_surface_temp_history", &TransientResult::back_surface_temp_history)
    .def_readwrite("final_time", &TransientResult::final_time)
    .def_readwrite("time_steps", &TransientResult::time_steps)
    .def_readwrite("converged", &TransientResult::converged);

// Add transient methods to ThermalAnalyzer bindings (find existing ThermalAnalyzer binding)
.def("analyze_transient", &ThermalAnalyzer::analyze_transient,
     "Perform transient thermal analysis",
     py::arg("initial_temp"),
     py::arg("heat_flux_func"),
     py::arg("coolant_temp_func"),
     py::arg("total_time"),
     py::arg("dt") = 0.0,
     py::arg("n_spatial_points") = 100)
.def("analyze_startup", &ThermalAnalyzer::analyze_startup,
     "Perform startup analysis",
     py::arg("initial_temp"),
     py::arg("heat_flux"),
     py::arg("coolant_temp"),
     py::arg("total_time"),
     py::arg("dt") = 0.0,
     py::arg("n_spatial_points") = 100)
.def("analyze_shutdown", &ThermalAnalyzer::analyze_shutdown,
     "Perform shutdown analysis",
     py::arg("initial_temp"),
     py::arg("coolant_temp"),
     py::arg("total_time"),
     py::arg("dt") = 0.0,
     py::arg("n_spatial_points") = 100);
```

```python
def run_transient_analysis(self, initial_temp, heat_flux_func, coolant_temp_func,
                          total_time, dt=0.0, n_spatial_points=100):
    """
    Run transient thermal analysis with time-varying boundary conditions.
    
    Args:
        initial_temp: Initial temperature (°C) - can be float (uniform) or array (profile)
        heat_flux_func: Function heat_flux(t) returning heat flux at time t (W/m²)
        coolant_temp_func: Function coolant_temp(t) returning coolant temp at time t (°C)
        total_time: Total simulation time (seconds)
        dt: Time step (seconds), auto-calculated if <= 0
        n_spatial_points: Number of spatial points in wall
    
    Returns:
        TransientResult object
    """
    # Convert Python functions to C++ std::function
    import thermal_analysis_py
    
    # Wrap Python functions
    def wrapped_heat_flux(t):
        return float(heat_flux_func(t))
    
    def wrapped_coolant_temp(t):
        return float(coolant_temp_func(t))
    
    # Convert initial_temp to list if needed
    if isinstance(initial_temp, (int, float)):
        initial_temp = [float(initial_temp)]
    else:
        initial_temp = [float(x) for x in initial_temp]
    
    cpp_result = self.analyzer.analyze_transient(
        initial_temp,
        wrapped_heat_flux,
        wrapped_coolant_temp,
        total_time,
        dt,
        n_spatial_points
    )
    
    return TransientResult(cpp_result)

def run_startup(self, initial_temp, heat_flux, coolant_temp, 
                total_time, dt=0.0, n_spatial_points=100):
    """
    Run startup analysis (heat flux ramps from 0 to final value).
    
    Args:
        initial_temp: Initial uniform temperature (°C)
        heat_flux: Final heat flux (W/m²)
        coolant_temp: Coolant temperature (°C)
        total_time: Total simulation time (seconds)
        dt: Time step (seconds), auto-calculated if <= 0
        n_spatial_points: Number of spatial points
    
    Returns:
        TransientResult object
    """
    cpp_result = self.analyzer.analyze_startup(
        float(initial_temp),
        float(heat_flux),
        float(coolant_temp),
        total_time,
        dt,
        n_spatial_points
    )
    return TransientResult(cpp_result)

def run_shutdown(self, initial_temp, coolant_temp, 
                total_time, dt=0.0, n_spatial_points=100):
    """
    Run shutdown analysis (heat flux goes to zero).
    
    Args:
        initial_temp: Initial uniform temperature (°C)
        coolant_temp: Coolant temperature (°C)
        total_time: Total simulation time (seconds)
        dt: Time step (seconds), auto-calculated if <= 0
        n_spatial_points: Number of spatial points
    
    Returns:
        TransientResult object
    """
    cpp_result = self.analyzer.analyze_shutdown(
        float(initial_temp),
        float(coolant_temp),
        total_time,
        dt,
        n_spatial_points
    )
    return TransientResult(cpp_result)

# Add TransientResult wrapper class (add before ThermalAnalysis class)
class TransientResult:
    """Wrapper for C++ TransientResult with additional Python methods."""
    
    def __init__(self, cpp_result):
        self.time_points = np.array(cpp_result.time_points)
        self.temperature_history = [np.array(profile) for profile in cpp_result.temperature_history]
        self.max_temperature_history = np.array(cpp_result.max_temperature_history)
        self.back_surface_temp_history = np.array(cpp_result.back_surface_temp_history)
        self.final_time = cpp_result.final_time
        self.time_steps = cpp_result.time_steps
        self.converged = cpp_result.converged
        self._cpp_result = cpp_result
    
    def __repr__(self):
        return (f"TransientResult(time_points={len(self.time_points)}, "
                f"final_time={self.final_time:.2f}s, converged={self.converged})")
    
    def get_temperature_at_time(self, t):
        """Get temperature profile at specific time (interpolated)."""
        if len(self.time_points) == 0:
            return None
        
        # Find closest time point
        idx = np.argmin(np.abs(self.time_points - t))
        return self.temperature_history[idx]
    
    def to_dict(self):
        """Convert to dictionary for easy serialization."""
        return {
            'time_points': self.time_points.tolist(),
            'temperature_history': [profile.tolist() for profile in self.temperature_history],
            'max_temperature_history': self.max_temperature_history.tolist(),
            'back_surface_temp_history': self.back_surface_temp_history.tolist(),
            'final_time': self.final_time,
            'time_steps': self.time_steps,
            'converged': self.converged
        }
```

```markdown
## Future Work

- [X] Implement temperature-dependent material properties
- [X] Add transient thermal analysis for startup/shutdown
- [ ] Include neutron damage modeling
```

```markdown
## Transient Thermal Analysis (Startup/Shutdown)

### Overview

The system now supports transient thermal analysis for modeling reactor startup and shutdown scenarios. This capability solves the time-dependent heat equation:

```

```plaintext

### Features

- **Time-stepping solver**: Explicit finite difference method with automatic time step calculation
- **Time-varying boundary conditions**: Support for time-dependent heat flux and coolant temperature
- **Startup modeling**: Heat flux ramps from zero to operating value
- **Shutdown modeling**: Heat flux goes to zero, wall cools down
- **Temperature history**: Full temperature profile evolution over time

### Usage

**Startup Analysis:**
from calculations.python.thermal_analysis import ThermalAnalysis, MaterialLibrary

# Load material with extended properties (cp, rho)
library = MaterialLibrary()
tungsten = library.load_from_json('tungsten_properties.json', 'tungsten')
analyzer = ThermalAnalysis(material=tungsten, use_temp_dependent=True)

# Run startup: initial temp 300°C, ramp to 10 MW/m² over 100 seconds
result = analyzer.run_startup(
    initial_temp=300.0,
    heat_flux=10e6,
    coolant_temp=300.0,
    total_time=100.0  # seconds
)

# Plot temperature evolution
import matplotlib.pyplot as plt
plt.plot(result.time_points, result.max_temperature_history)
plt.xlabel('Time (s)')
plt.ylabel('Max Temperature (°C)')
plt.title('Startup Temperature Evolution')
plt.show()**Shutdown Analysis:**ython
# Run shutdown: start from steady-state, cool down
result = analyzer.run_shutdown(
    initial_temp=2450.0,  # Steady-state max temperature
    coolant_temp=300.0,
    total_time=200.0  # seconds
)**Custom Transient Analysis:**ython
# Define time-varying boundary conditions
def heat_flux_profile(t):
    if t < 50:
        return 10e6 * (t / 50.0)  # Ramp up
    elif t < 150:
        return 10e6  # Steady operation
    else:
        return 10e6 * (1.0 - (t - 150) / 50.0)  # Ramp down

def coolant_temp_profile(t):
    return 300.0 + 50.0 * (1.0 - np.exp(-t / 20.0))  # Gradual warm-up

result = analyzer.run_transient_analysis(
    initial_temp=300.0,
    heat_flux_func=heat_flux_profile,
    coolant_temp_func=coolant_temp_profile,
    total_time=200.0
)### Implementation Details

- **Time Step Calculation**: Automatically calculates stable time step using CFL condition
- **Spatial Discretization**: Configurable number of points (default 100)
- **Boundary Conditions**: 
  - Front surface: Heat flux boundary condition
  - Back surface: Convective cooling boundary condition
- **Material Properties**: Uses temperature-dependent k, cp, and ρ when available

### Requirements

Transient analysis requires materials with specific heat capacity and density defined. Ensure your material JSON files include these properties (Phase 4 extended properties).
```

```python
# Run shutdown: start from steady-state, cool down
result = analyzer.run_shutdown(
    initial_temp=2450.0,  # Steady-state max temperature
    coolant_temp=300.0,
    total_time=200.0  # seconds
)
```

```python
# Define time-varying boundary conditions
def heat_flux_profile(t):
    if t < 50:
        return 10e6 * (t / 50.0)  # Ramp up
    elif t < 150:
        return 10e6  # Steady operation
    else:
        return 10e6 * (1.0 - (t - 150) / 50.0)  # Ramp down

def coolant_temp_profile(t):
    return 300.0 + 50.0 * (1.0 - np.exp(-t / 20.0))  # Gradual warm-up

result = analyzer.run_transient_analysis(
    initial_temp=300.0,
    heat_flux_func=heat_flux_profile,
    coolant_temp_func=coolant_temp_profile,
    total_time=200.0
)
```

```plaintext

This adds transient thermal analysis for startup/shutdown modeling. The implementation uses explicit finite difference with automatic time step calculation for stability.

Should I create a test script to demonstrate the transient analysis, or help with any specific part of the implementation?
```

---

**User**

create a Comprehensive test script to demonstrate the transient analysis using high fidelity graphics

---

**Cursor**


Reviewing existing test scripts to understand the style and structure, then creating a test script for transient analysis with high-fidelity graphics.



Creating a test script for transient analysis with high-fidelity graphics, following the existing test script style:



Comprehensive transient analysis test script with high-fidelity graphics:

```python
"""
Comprehensive Test Suite for Transient Thermal Analysis (Startup/Shutdown)

This test suite demonstrates transient thermal analysis capabilities for
fusion reactor startup and shutdown scenarios with high-fidelity visualizations.

Features:
- Startup analysis with heat flux ramp-up
- Shutdown analysis with cooling
- Custom transient scenarios
- Temperature evolution heatmaps
- 3D surface plots
- Time-lapse animations
- Multi-scenario comparisons
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from thermal_analysis import ThermalAnalysis, MaterialLibrary, TransientResult
import thermal_analysis_py
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch
from matplotlib.colors import LinearSegmentedColormap
from mpl_toolkits.mplot3d import Axes3D
from matplotlib.animation import FuncAnimation
import matplotlib.patches as mpatches

# Set style for professional plots
plt.style.use('seaborn-v0_8-darkgrid')
plt.rcParams['figure.facecolor'] = 'white'
plt.rcParams['axes.facecolor'] = 'white'
plt.rcParams['font.size'] = 11
plt.rcParams['axes.labelsize'] = 12
plt.rcParams['axes.titlesize'] = 14
plt.rcParams['xtick.labelsize'] = 10
plt.rcParams['ytick.labelsize'] = 10
plt.rcParams['legend.fontsize'] = 10

# Custom colormap for temperature visualization
colors_temp = ['#000080', '#0000FF', '#00FFFF', '#00FF00', '#FFFF00', '#FF8000', '#FF0000', '#800000']
n_bins = 256
temp_cmap = LinearSegmentedColormap.from_list('temperature', colors_temp, N=n_bins)

def comprehensive_transient_analysis_test():
    """
    Comprehensive test of transient thermal analysis.
    Generates multiple visually striking plots and animations.
    """
    
    print("=" * 80)
    print("COMPREHENSIVE TRANSIENT THERMAL ANALYSIS TEST")
    print("=" * 80)
    print()
    
    # Initialize
    library = MaterialLibrary()
    results_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'results')
    os.makedirs(results_dir, exist_ok=True)
    
    # Load material with extended properties (required for transient analysis)
    print("Loading material properties...")
    tungsten = library.load_from_json('tungsten_properties.json', 'tungsten')
    print(f"✓ Loaded: {tungsten.get_material_name()}")
    print(f"  Has specific heat: {tungsten.has_specific_heat()}")
    print(f"  Has density: {tungsten.has_density()}")
    if not tungsten.has_specific_heat() or not tungsten.has_density():
        print("⚠ WARNING: Material missing cp or ρ - transient analysis may use fallback values")
    print()
    
    # Create analyzer
    analyzer = ThermalAnalysis(material=tungsten, h=7000.0, thickness=0.01, use_temp_dependent=True)
    
    # ========================================================================
    # TEST 1: Startup Analysis - Heat Flux Ramp-Up
    # ========================================================================
    print("TEST 1: Startup Analysis - Heat Flux Ramp-Up")
    print("-" * 80)
    
    initial_temp = 300.0  # °C
    final_heat_flux = 10e6  # 10 MW/m²
    coolant_temp = 300.0  # °C
    startup_time = 100.0  # seconds
    
    print(f"Initial temperature: {initial_temp:.0f}°C")
    print(f"Final heat flux: {final_heat_flux/1e6:.1f} MW/m²")
    print(f"Coolant temperature: {coolant_temp:.0f}°C")
    print(f"Startup time: {startup_time:.0f} seconds")
    print("Running startup analysis...")
    
    result_startup = analyzer.run_startup(
        initial_temp=initial_temp,
        heat_flux=final_heat_flux,
        coolant_temp=coolant_temp,
        total_time=startup_time,
        dt=0.0,  # Auto-calculate
        n_spatial_points=100
    )
    
    print(f"✓ Completed: {result_startup.time_steps} time steps")
    print(f"  Final max temperature: {result_startup.max_temperature_history[-1]:.1f}°C")
    print(f"  Final back surface temp: {result_startup.back_surface_temp_history[-1]:.1f}°C")
    print()
    
    # Create comprehensive startup visualization
    fig1 = plt.figure(figsize=(18, 12))
    gs = fig1.add_gridspec(3, 3, hspace=0.35, wspace=0.3)
    
    # Plot 1: Temperature evolution over time (key locations)
    ax1 = fig1.add_subplot(gs[0, 0])
    ax1.plot(result_startup.time_points, result_startup.max_temperature_history, 
             'r-', linewidth=3, label='Plasma-facing surface', marker='o', markersize=4, markevery=10)
    ax1.plot(result_startup.time_points, result_startup.back_surface_temp_history, 
             'b-', linewidth=3, label='Coolant interface', marker='s', markersize=4, markevery=10)
    ax1.axhline(y=2000, color='orange', linestyle='--', linewidth=2, label='Operating limit (2000°C)')
    ax1.fill_between(result_startup.time_points, 2000, 2500, alpha=0.1, color='red', label='Warning zone')
    ax1.set_xlabel('Time (s)', fontweight='bold')
    ax1.set_ylabel('Temperature (°C)', fontweight='bold')
    ax1.set_title('Temperature Evolution: Startup', fontweight='bold', fontsize=13)
    ax1.grid(True, alpha=0.3, linestyle=':')
    ax1.legend(loc='best', framealpha=0.9)
    
    # Plot 2: Temperature profile evolution (heatmap)
    ax2 = fig1.add_subplot(gs[0, 1:])
    distance = np.linspace(0, 10, len(result_startup.temperature_history[0]))  # mm
    time_array = result_startup.time_points
    
    # Create 2D array for heatmap
    temp_2d = np.array([profile for profile in result_startup.temperature_history])
    
    im = ax2.contourf(time_array, distance, temp_2d.T, levels=50, cmap=temp_cmap, extend='both')
    ax2.contour(time_array, distance, temp_2d.T, levels=20, colors='black', alpha=0.2, linewidths=0.5)
    cbar = plt.colorbar(im, ax=ax2)
    cbar.set_label('Temperature (°C)', fontweight='bold', rotation=270, labelpad=20)
    ax2.set_xlabel('Time (s)', fontweight='bold')
    ax2.set_ylabel('Distance from Back Surface (mm)', fontweight='bold')
    ax2.set_title('Temperature Profile Evolution: Startup Heatmap', fontweight='bold', fontsize=13)
    
    # Add annotations
    ax2.annotate('Plasma\nSurface', xy=(startup_time*0.9, 10), 
                xytext=(startup_time*0.7, 8),
                arrowprops=dict(arrowstyle='->', color='white', lw=2),
                fontsize=10, fontweight='bold', color='white',
                bbox=dict(boxstyle='round,pad=0.5', facecolor='black', alpha=0.7))
    ax2.annotate('Coolant\nInterface', xy=(startup_time*0.9, 0), 
                xytext=(startup_time*0.7, 2),
                arrowprops=dict(arrowstyle='->', color='white', lw=2),
                fontsize=10, fontweight='bold', color='white',
                bbox=dict(boxstyle='round,pad=0.5', facecolor='black', alpha=0.7))
    
    # Plot 3: Temperature profiles at selected times
    ax3 = fig1.add_subplot(gs[1, :])
    selected_times = [0, startup_time*0.25, startup_time*0.5, startup_time*0.75, startup_time]
    colors_time = ['#0000FF', '#00FFFF', '#00FF00', '#FFFF00', '#FF0000']
    
    for i, t in enumerate(selected_times):
        idx = np.argmin(np.abs(result_startup.time_points - t))
        profile = result_startup.temperature_history[idx]
        ax3.plot(distance, profile, linewidth=3, 
                label=f't = {result_startup.time_points[idx]:.1f} s',
                color=colors_time[i], marker='o', markersize=3, markevery=10)
    
    ax3.set_xlabel('Distance from Back Surface (mm)', fontweight='bold')
    ax3.set_ylabel('Temperature (°C)', fontweight='bold')
    ax3.set_title('Temperature Profiles at Selected Times: Startup', fontweight='bold', fontsize=13)
    ax3.grid(True, alpha=0.3, linestyle=':')
    ax3.legend(loc='best', framealpha=0.9, ncol=3)
    
    # Plot 4: Temperature gradient evolution
    ax4 = fig1.add_subplot(gs[2, 0])
    temp_gradients = []
    for profile in result_startup.temperature_history:
        grad = np.gradient(profile, distance)
        temp_gradients.append(np.max(np.abs(grad)))
    
    ax4.plot(result_startup.time_points, temp_gradients, 'g-', linewidth=3, marker='o', markersize=4, markevery=10)
    ax4.set_xlabel('Time (s)', fontweight='bold')
    ax4.set_ylabel('Max Temperature Gradient (°C/mm)', fontweight='bold')
    ax4.set_title('Temperature Gradient Evolution', fontweight='bold', fontsize=13)
    ax4.grid(True, alpha=0.3, linestyle=':')
    
    # Plot 5: Heat flux profile (ramp-up)
    ax5 = fig1.add_subplot(gs[2, 1])
    # Calculate heat flux at each time (ramp over first 10% of time)
    ramp_time = startup_time * 0.1
    heat_flux_profile = []
    for t in result_startup.time_points:
        if t < ramp_time:
            q = final_heat_flux * (t / ramp_time)
        else:
            q = final_heat_flux
        heat_flux_profile.append(q / 1e6)  # Convert to MW/m²
    
    ax5.plot(result_startup.time_points, heat_flux_profile, 'r-', linewidth=3, marker='s', markersize=4, markevery=10)
    ax5.fill_between(result_startup.time_points, heat_flux_profile, alpha=0.3, color='red')
    ax5.set_xlabel('Time (s)', fontweight='bold')
    ax5.set_ylabel('Heat Flux (MW/m²)', fontweight='bold')
    ax5.set_title('Heat Flux Profile: Startup Ramp', fontweight='bold', fontsize=13)
    ax5.grid(True, alpha=0.3, linestyle=':')
    
    # Plot 6: Summary statistics
    ax6 = fig1.add_subplot(gs[2, 2])
    ax6.axis('off')
    
    summary_text = "STARTUP ANALYSIS SUMMARY\n" + "="*40 + "\n\n"
    summary_text += f"Initial Temp: {initial_temp:.0f}°C\n"
    summary_text += f"Final Max Temp: {result_startup.max_temperature_history[-1]:.1f}°C\n"
    summary_text += f"Final Back Temp: {result_startup.back_surface_temp_history[-1]:.1f}°C\n"
    summary_text += f"Temperature Rise: {result_startup.max_temperature_history[-1] - initial_temp:.1f}°C\n\n"
    summary_text += f"Time Steps: {result_startup.time_steps}\n"
    summary_text += f"Time Points Saved: {len(result_startup.time_points)}\n"
    summary_text += f"Final Time: {result_startup.final_time:.2f} s\n\n"
    summary_text += f"Heat Flux: {final_heat_flux/1e6:.1f} MW/m²\n"
    summary_text += f"Coolant Temp: {coolant_temp:.0f}°C\n"
    
    ax6.text(0.1, 0.5, summary_text, fontsize=10, family='monospace',
            verticalalignment='center', bbox=dict(boxstyle='round', 
            facecolor='lightblue', alpha=0.8, edgecolor='black', linewidth=2))
    
    plt.suptitle('Reactor Startup Analysis: Transient Thermal Response', 
                 fontsize=16, fontweight='bold', y=0.995)
    
    output_path1 = os.path.join(results_dir, 'transient_startup_analysis.png')
    plt.savefig(output_path1, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"✓ Saved: {output_path1}\n")
    
    # ========================================================================
    # TEST 2: Shutdown Analysis - Cooling Down
    # ========================================================================
    print("TEST 2: Shutdown Analysis - Cooling Down")
    print("-" * 80)
    
    # Start from steady-state temperature
    steady_state_result = analyzer.run_analysis(final_heat_flux, coolant_temp)
    shutdown_initial_temp = steady_state_result.max_temperature
    shutdown_time = 200.0  # seconds
    
    print(f"Initial temperature: {shutdown_initial_temp:.1f}°C (steady-state)")
    print(f"Coolant temperature: {coolant_temp:.0f}°C")
    print(f"Shutdown time: {shutdown_time:.0f} seconds")
    print("Running shutdown analysis...")
    
    result_shutdown = analyzer.run_shutdown(
        initial_temp=shutdown_initial_temp,
        coolant_temp=coolant_temp,
        total_time=shutdown_time,
        dt=0.0,
        n_spatial_points=100
    )
    
    print(f"✓ Completed: {result_shutdown.time_steps} time steps")
    print(f"  Final max temperature: {result_shutdown.max_temperature_history[-1]:.1f}°C")
    print(f"  Temperature drop: {shutdown_initial_temp - result_shutdown.max_temperature_history[-1]:.1f}°C")
    print()
    
    # Create shutdown visualization
    fig2 = plt.figure(figsize=(18, 12))
    gs2 = fig2.add_gridspec(3, 3, hspace=0.35, wspace=0.3)
    
    # Similar plots for shutdown
    ax1 = fig2.add_subplot(gs2[0, 0])
    ax1.plot(result_shutdown.time_points, result_shutdown.max_temperature_history, 
             'r-', linewidth=3, label='Plasma-facing surface', marker='o', markersize=4, markevery=10)
    ax1.plot(result_shutdown.time_points, result_shutdown.back_surface_temp_history, 
             'b-', linewidth=3, label='Coolant interface', marker='s', markersize=4, markevery=10)
    ax1.axhline(y=coolant_temp, color='green', linestyle='--', linewidth=2, label=f'Coolant temp ({coolant_temp:.0f}°C)')
    ax1.set_xlabel('Time (s)', fontweight='bold')
    ax1.set_ylabel('Temperature (°C)', fontweight='bold')
    ax1.set_title('Temperature Evolution: Shutdown', fontweight='bold', fontsize=13)
    ax1.grid(True, alpha=0.3, linestyle=':')
    ax1.legend(loc='best', framealpha=0.9)
    ax1.invert_yaxis()  # Show cooling trend
    
    # Heatmap
    ax2 = fig2.add_subplot(gs2[0, 1:])
    temp_2d_shutdown = np.array([profile for profile in result_shutdown.temperature_history])
    time_array_shutdown = result_shutdown.time_points
    
    im = ax2.contourf(time_array_shutdown, distance, temp_2d_shutdown.T, levels=50, cmap=temp_cmap, extend='both')
    ax2.contour(time_array_shutdown, distance, temp_2d_shutdown.T, levels=20, colors='black', alpha=0.2, linewidths=0.5)
    cbar = plt.colorbar(im, ax=ax2)
    cbar.set_label('Temperature (°C)', fontweight='bold', rotation=270, labelpad=20)
    ax2.set_xlabel('Time (s)', fontweight='bold')
    ax2.set_ylabel('Distance from Back Surface (mm)', fontweight='bold')
    ax2.set_title('Temperature Profile Evolution: Shutdown Heatmap', fontweight='bold', fontsize=13)
    
    # Temperature profiles at selected times
    ax3 = fig2.add_subplot(gs2[1, :])
    selected_times_shutdown = [0, shutdown_time*0.25, shutdown_time*0.5, shutdown_time*0.75, shutdown_time]
    
    for i, t in enumerate(selected_times_shutdown):
        idx = np.argmin(np.abs(result_shutdown.time_points - t))
        profile = result_shutdown.temperature_history[idx]
        ax3.plot(distance, profile, linewidth=3, 
                label=f't = {result_shutdown.time_points[idx]:.1f} s',
                color=colors_time[i], marker='o', markersize=3, markevery=10)
    
    ax3.set_xlabel('Distance from Back Surface (mm)', fontweight='bold')
    ax3.set_ylabel('Temperature (°C)', fontweight='bold')
    ax3.set_title('Temperature Profiles at Selected Times: Shutdown', fontweight='bold', fontsize=13)
    ax3.grid(True, alpha=0.3, linestyle=':')
    ax3.legend(loc='best', framealpha=0.9, ncol=3)
    
    # Cooling rate
    ax4 = fig2.add_subplot(gs2[2, 0])
    cooling_rates = []
    for i in range(1, len(result_shutdown.max_temperature_history)):
        dt = result_shutdown.time_points[i] - result_shutdown.time_points[i-1]
        dT = result_shutdown.max_temperature_history[i] - result_shutdown.max_temperature_history[i-1]
        cooling_rates.append(-dT / dt)  # Negative because cooling
    
    ax4.plot(result_shutdown.time_points[1:], cooling_rates, 'b-', linewidth=3, marker='o', markersize=4, markevery=10)
    ax4.set_xlabel('Time (s)', fontweight='bold')
    ax4.set_ylabel('Cooling Rate (°C/s)', fontweight='bold')
    ax4.set_title('Cooling Rate Evolution', fontweight='bold', fontsize=13)
    ax4.grid(True, alpha=0.3, linestyle=':')
    
    # Temperature vs time (log scale for exponential decay)
    ax5 = fig2.add_subplot(gs2[2, 1])
    temp_excess = result_shutdown.max_temperature_history - coolant_temp
    ax5.semilogy(result_shutdown.time_points, temp_excess, 'r-', linewidth=3, marker='s', markersize=4, markevery=10)
    ax5.set_xlabel('Time (s)', fontweight='bold')
    ax5.set_ylabel('Temperature Excess (log scale, °C)', fontweight='bold')
    ax5.set_title('Exponential Cooling Decay', fontweight='bold', fontsize=13)
    ax5.grid(True, alpha=0.3, linestyle=':')
    
    # Summary
    ax6 = fig2.add_subplot(gs2[2, 2])
    ax6.axis('off')
    
    summary_text = "SHUTDOWN ANALYSIS SUMMARY\n" + "="*40 + "\n\n"
    summary_text += f"Initial Temp: {shutdown_initial_temp:.1f}°C\n"
    summary_text += f"Final Max Temp: {result_shutdown.max_temperature_history[-1]:.1f}°C\n"
    summary_text += f"Temperature Drop: {shutdown_initial_temp - result_shutdown.max_temperature_history[-1]:.1f}°C\n"
    summary_text += f"Cooling Time: {shutdown_time:.0f} s\n\n"
    summary_text += f"Time Steps: {result_shutdown.time_steps}\n"
    summary_text += f"Final Time: {result_shutdown.final_time:.2f} s\n\n"
    summary_text += f"Max Cooling Rate: {max(cooling_rates):.2f}°C/s\n"
    summary_text += f"Avg Cooling Rate: {np.mean(cooling_rates):.2f}°C/s\n"
    
    ax6.text(0.1, 0.5, summary_text, fontsize=10, family='monospace',
            verticalalignment='center', bbox=dict(boxstyle='round', 
            facecolor='lightcoral', alpha=0.8, edgecolor='black', linewidth=2))
    
    plt.suptitle('Reactor Shutdown Analysis: Transient Thermal Response', 
                 fontsize=16, fontweight='bold', y=0.995)
    
    output_path2 = os.path.join(results_dir, 'transient_shutdown_analysis.png')
    plt.savefig(output_path2, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"✓ Saved: {output_path2}\n")
    
    # ========================================================================
    # TEST 3: Complete Cycle (Startup + Operation + Shutdown)
    # ========================================================================
    print("TEST 3: Complete Cycle Analysis")
    print("-" * 80)
    
    # Define cycle phases
    startup_duration = 50.0  # seconds
    operation_duration = 100.0  # seconds
    shutdown_duration = 150.0  # seconds
    total_cycle_time = startup_duration + operation_duration + shutdown_duration
    
    def heat_flux_cycle(t):
        """Heat flux profile for complete cycle"""
        if t < startup_duration:
            # Ramp up
            return final_heat_flux * (t / startup_duration)
        elif t < startup_duration + operation_duration:
            # Steady operation
            return final_heat_flux
        else:
            # Ramp down
            ramp_down_time = t - (startup_duration + operation_duration)
            ramp_down_duration = shutdown_duration
            if ramp_down_time < ramp_down_duration:
                return final_heat_flux * (1.0 - ramp_down_time / ramp_down_duration)
            else:
                return 0.0
    
    def coolant_temp_cycle(t):
        """Coolant temperature profile (may warm up slightly during operation)"""
        return coolant_temp + 20.0 * (1.0 - np.exp(-t / 30.0))
    
    print(f"Cycle phases:")
    print(f"  Startup: 0-{startup_duration:.0f} s")
    print(f"  Operation: {startup_duration:.0f}-{startup_duration + operation_duration:.0f} s")
    print(f"  Shutdown: {startup_duration + operation_duration:.0f}-{total_cycle_time:.0f} s")
    print("Running complete cycle analysis...")
    
    result_cycle = analyzer.run_transient_analysis(
        initial_temp=initial_temp,
        heat_flux_func=heat_flux_cycle,
        coolant_temp_func=coolant_temp_cycle,
        total_time=total_cycle_time,
        dt=0.0,
        n_spatial_points=100
    )
    
    print(f"✓ Completed: {result_cycle.time_steps} time steps")
    print()
    
    # Create cycle visualization
    fig3 = plt.figure(figsize=(20, 14))
    gs3 = fig3.add_gridspec(4, 3, hspace=0.4, wspace=0.3)
    
    # Plot 1: Temperature evolution (complete cycle)
    ax1 = fig3.add_subplot(gs3[0, :])
    ax1.plot(result_cycle.time_points, result_cycle.max_temperature_history, 
             'r-', linewidth=3, label='Plasma-facing surface', marker='o', markersize=3, markevery=20)
    ax1.plot(result_cycle.time_points, result_cycle.back_surface_temp_history, 
             'b-', linewidth=3, label='Coolant interface', marker='s', markersize=3, markevery=20)
    ax1.axvline(x=startup_duration, color='green', linestyle='--', linewidth=2, alpha=0.7, label='Startup complete')
    ax1.axvline(x=startup_duration + operation_duration, color='orange', linestyle='--', linewidth=2, alpha=0.7, label='Shutdown begins')
    ax1.axhline(y=2000, color='red', linestyle=':', linewidth=2, alpha=0.7, label='Operating limit')
    ax1.fill_between([startup_duration, startup_duration + operation_duration], 
                     2000, 2500, alpha=0.1, color='red', label='Operation zone')
    ax1.set_xlabel('Time (s)', fontweight='bold')
    ax1.set_ylabel('Temperature (°C)', fontweight='bold')
    ax1.set_title('Complete Cycle: Temperature Evolution', fontweight='bold', fontsize=14)
    ax1.grid(True, alpha=0.3, linestyle=':')
    ax1.legend(loc='best', framealpha=0.9, ncol=3)
    
    # Plot 2: Heat flux profile
    ax2 = fig3.add_subplot(gs3[1, 0])
    heat_flux_cycle_array = [heat_flux_cycle(t) / 1e6 for t in result_cycle.time_points]
    ax2.plot(result_cycle.time_points, heat_flux_cycle_array, 'r-', linewidth=3, marker='s', markersize=3, markevery=20)
    ax2.fill_between(result_cycle.time_points, heat_flux_cycle_array, alpha=0.3, color='red')
    ax2.axvline(x=startup_duration, color='green', linestyle='--', linewidth=2, alpha=0.7)
    ax2.axvline(x=startup_duration + operation_duration, color='orange', linestyle='--', linewidth=2, alpha=0.7)
    ax2.set_xlabel('Time (s)', fontweight='bold')
    ax2.set_ylabel('Heat Flux (MW/m²)', fontweight='bold')
    ax2.set_title('Heat Flux Profile: Complete Cycle', fontweight='bold', fontsize=13)
    ax2.grid(True, alpha=0.3, linestyle=':')
    
    # Plot 3: 3D surface plot
    ax3 = fig3.add_subplot(gs3[1, 1:], projection='3d')
    temp_2d_cycle = np.array([profile for profile in result_cycle.temperature_history])
    T_mesh, X_mesh = np.meshgrid(result_cycle.time_points, distance)
    
    surf = ax3.plot_surface(T_mesh, X_mesh, temp_2d_cycle.T, 
                            cmap=temp_cmap, alpha=0.9, linewidth=0, antialiased=True)
    ax3.set_xlabel('Time (s)', fontweight='bold')
    ax3.set_ylabel('Distance (mm)', fontweight='bold')
    ax3.set_zlabel('Temperature (°C)', fontweight='bold')
    ax3.set_title('3D Temperature Evolution', fontweight='bold', fontsize=13)
    fig3.colorbar(surf, ax=ax3, shrink=0.5, aspect=20, label='Temperature (°C)')
    
    # Plot 4: Heatmap
    ax4 = fig3.add_subplot(gs3[2, :])
    im = ax4.contourf(result_cycle.time_points, distance, temp_2d_cycle.T, levels=50, cmap=temp_cmap, extend='both')
    ax4.contour(result_cycle.time_points, distance, temp_2d_cycle.T, levels=20, colors='black', alpha=0.2, linewidths=0.5)
    ax4.axvline(x=startup_duration, color='green', linestyle='--', linewidth=2, alpha=0.7)
    ax4.axvline(x=startup_duration + operation_duration, color='orange', linestyle='--', linewidth=2, alpha=0.7)
    cbar = plt.colorbar(im, ax=ax4)
    cbar.set_label('Temperature (°C)', fontweight='bold', rotation=270, labelpad=20)
    ax4.set_xlabel('Time (s)', fontweight='bold')
    ax4.set_ylabel('Distance from Back Surface (mm)', fontweight='bold')
    ax4.set_title('Temperature Profile Evolution: Complete Cycle Heatmap', fontweight='bold', fontsize=13)
    
    # Add phase labels
    ax4.text(startup_duration/2, 8, 'STARTUP', ha='center', fontsize=12, fontweight='bold',
            bbox=dict(boxstyle='round', facecolor='lightgreen', alpha=0.7))
    ax4.text(startup_duration + operation_duration/2, 8, 'OPERATION', ha='center', fontsize=12, fontweight='bold',
            bbox=dict(boxstyle='round', facecolor='lightyellow', alpha=0.7))
    ax4.text(startup_duration + operation_duration + shutdown_duration/2, 8, 'SHUTDOWN', ha='center', fontsize=12, fontweight='bold',
            bbox=dict(boxstyle='round', facecolor='lightcoral', alpha=0.7))
    
    # Plot 5: Key metrics comparison
    ax5 = fig3.add_subplot(gs3[3, 0])
    metrics = ['Startup\nMax Temp', 'Operation\nMax Temp', 'Shutdown\nFinal Temp']
    startup_idx = np.argmin(np.abs(result_cycle.time_points - startup_duration))
    operation_idx = np.argmin(np.abs(result_cycle.time_points - (startup_duration + operation_duration/2)))
    shutdown_idx = -1
    
    metric_values = [
        result_cycle.max_temperature_history[startup_idx],
        result_cycle.max_temperature_history[operation_idx],
        result_cycle.max_temperature_history[shutdown_idx]
    ]
    
    bars = ax5.bar(metrics, metric_values, color=['lightgreen', 'lightyellow', 'lightcoral'], 
                   edgecolor='black', linewidth=2, alpha=0.8)
    ax5.axhline(y=2000, color='red', linestyle='--', linewidth=2, label='Operating limit')
    ax5.set_ylabel('Temperature (°C)', fontweight='bold')
    ax5.set_title('Key Temperature Metrics', fontweight='bold', fontsize=13)
    ax5.grid(True, alpha=0.3, linestyle=':', axis='y')
    ax5.legend(loc='best', framealpha=0.9)
    
    # Add value labels
    for bar, val in zip(bars, metric_values):
        height = bar.get_height()
        ax5.text(bar.get_x() + bar.get_width()/2., height,
                f'{val:.0f}°C', ha='center', va='bottom', fontsize=10, fontweight='bold')
    
    # Plot 6: Temperature gradient evolution
    ax6 = fig3.add_subplot(gs3[3, 1])
    temp_gradients_cycle = []
    for profile in result_cycle.temperature_history:
        grad = np.gradient(profile, distance)
        temp_gradients_cycle.append(np.max(np.abs(grad)))
    
    ax6.plot(result_cycle.time_points, temp_gradients_cycle, 'g-', linewidth=3, marker='o', markersize=3, markevery=20)
    ax6.axvline(x=startup_duration, color='green', linestyle='--', linewidth=2, alpha=0.7)
    ax6.axvline(x=startup_duration + operation_duration, color='orange', linestyle='--', linewidth=2, alpha=0.7)
    ax6.set_xlabel('Time (s)', fontweight='bold')
    ax6.set_ylabel('Max Temperature Gradient (°C/mm)', fontweight='bold')
    ax6.set_title('Temperature Gradient Evolution', fontweight='bold', fontsize=13)
    ax6.grid(True, alpha=0.3, linestyle=':')
    
    # Plot 7: Summary
    ax7 = fig3.add_subplot(gs3[3, 2])
    ax7.axis('off')
    
    summary_text = "COMPLETE CYCLE SUMMARY\n" + "="*40 + "\n\n"
    summary_text += f"Startup Duration: {startup_duration:.0f} s\n"
    summary_text += f"Operation Duration: {operation_duration:.0f} s\n"
    summary_text += f"Shutdown Duration: {shutdown_duration:.0f} s\n"
    summary_text += f"Total Cycle Time: {total_cycle_time:.0f} s\n\n"
    summary_text += f"Peak Temperature: {max(result_cycle.max_temperature_history):.1f}°C\n"
    summary_text += f"Operation Temp: {result_cycle.max_temperature_history[operation_idx]:.1f}°C\n"
    summary_text += f"Final Temp: {result_cycle.max_temperature_history[-1]:.1f}°C\n\n"
    summary_text += f"Time Steps: {result_cycle.time_steps}\n"
    summary_text += f"Converged: {'Yes' if result_cycle.converged else 'No'}\n"
    
    ax7.text(0.1, 0.5, summary_text, fontsize=10, family='monospace',
            verticalalignment='center', bbox=dict(boxstyle='round', 
            facecolor='lightblue', alpha=0.8, edgecolor='black', linewidth=2))
    
    plt.suptitle('Complete Reactor Cycle: Startup → Operation → Shutdown', 
                 fontsize=16, fontweight='bold', y=0.995)
    
    output_path3 = os.path.join(results_dir, 'transient_complete_cycle.png')
    plt.savefig(output_path3, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"✓ Saved: {output_path3}\n")
    
    # ========================================================================
    # TEST 4: Comparison Plot (Startup vs Shutdown)
    # ========================================================================
    print("TEST 4: Startup vs Shutdown Comparison")
    print("-" * 80)
    
    fig4, axes = plt.subplots(2, 2, figsize=(16, 12))
    
    # Plot 1: Temperature evolution comparison
    axes[0, 0].plot(result_startup.time_points, result_startup.max_temperature_history, 
                    'r-', linewidth=3, label='Startup: Plasma surface', marker='o', markersize=4, markevery=10)
    axes[0, 0].plot(result_shutdown.time_points, result_shutdown.max_temperature_history, 
                    'b-', linewidth=3, label='Shutdown: Plasma surface', marker='s', markersize=4, markevery=10)
    axes[0, 0].set_xlabel('Time (s)', fontweight='bold')
    axes[0, 0].set_ylabel('Temperature (°C)', fontweight='bold')
    axes[0, 0].set_title('Temperature Evolution: Startup vs Shutdown', fontweight='bold', fontsize=13)
    axes[0, 0].grid(True, alpha=0.3, linestyle=':')
    axes[0, 0].legend(loc='best', framealpha=0.9)
    
    # Plot 2: Rate of change comparison
    startup_rates = []
    for i in range(1, len(result_startup.max_temperature_history)):
        dt = result_startup.time_points[i] - result_startup.time_points[i-1]
        dT = result_startup.max_temperature_history[i] - result_startup.max_temperature_history[i-1]
        startup_rates.append(dT / dt)
    
    shutdown_rates = []
    for i in range(1, len(result_shutdown.max_temperature_history)):
        dt = result_shutdown.time_points[i] - result_shutdown.time_points[i-1]
        dT = result_shutdown.max_temperature_history[i] - result_shutdown.max_temperature_history[i-1]
        shutdown_rates.append(-dT / dt)  # Positive for comparison
    
    axes[0, 1].plot(result_startup.time_points[1:], startup_rates, 
                    'r-', linewidth=3, label='Heating rate (startup)', marker='o', markersize=4, markevery=10)
    axes[0, 1].plot(result_shutdown.time_points[1:], shutdown_rates, 
                    'b-', linewidth=3, label='Cooling rate (shutdown)', marker='s', markersize=4, markevery=10)
    axes[0, 1].set_xlabel('Time (s)', fontweight='bold')
    axes[0, 1].set_ylabel('Temperature Change Rate (°C/s)', fontweight='bold')
    axes[0, 1].set_title('Temperature Change Rates: Comparison', fontweight='bold', fontsize=13)
    axes[0, 1].grid(True, alpha=0.3, linestyle=':')
    axes[0, 1].legend(loc='best', framealpha=0.9)
    
    # Plot 3: Temperature profiles at mid-point
    mid_startup = len(result_startup.temperature_history) // 2
    mid_shutdown = len(result_shutdown.temperature_history) // 2
    
    axes[1, 0].plot(distance, result_startup.temperature_history[mid_startup], 
                    'r-', linewidth=3, label=f'Startup (t={result_startup.time_points[mid_startup]:.1f}s)', 
                    marker='o', markersize=4, markevery=10)
    axes[1, 0].plot(distance, result_shutdown.temperature_history[mid_shutdown], 
                    'b-', linewidth=3, label=f'Shutdown (t={result_shutdown.time_points[mid_shutdown]:.1f}s)', 
                    marker='s', markersize=4, markevery=10)
    axes[1, 0].set_xlabel('Distance from Back Surface (mm)', fontweight='bold')
    axes[1, 0].set_ylabel('Temperature (°C)', fontweight='bold')
    axes[1, 0].set_title('Temperature Profiles: Mid-Point Comparison', fontweight='bold', fontsize=13)
    axes[1, 0].grid(True, alpha=0.3, linestyle=':')
    axes[1, 0].legend(loc='best', framealpha=0.9)
    
    # Plot 4: Summary statistics
    axes[1, 1].axis('off')
    
    comparison_text = "STARTUP vs SHUTDOWN COMPARISON\n" + "="*50 + "\n\n"
    comparison_text += "STARTUP:\n"
    comparison_text += f"  Initial Temp: {initial_temp:.0f}°C\n"
    comparison_text += f"  Final Temp: {result_startup.max_temperature_history[-1]:.1f}°C\n"
    comparison_text += f"  Temperature Rise: {result_startup.max_temperature_history[-1] - initial_temp:.1f}°C\n"
    comparison_text += f"  Duration: {startup_time:.0f} s\n"
    comparison_text += f"  Avg Heating Rate: {np.mean(startup_rates):.2f}°C/s\n\n"
    comparison_text += "SHUTDOWN:\n"
    comparison_text += f"  Initial Temp: {shutdown_initial_temp:.1f}°C\n"
    comparison_text += f"  Final Temp: {result_shutdown.max_temperature_history[-1]:.1f}°C\n"
    comparison_text += f"  Temperature Drop: {shutdown_initial_temp - result_shutdown.max_temperature_history[-1]:.1f}°C\n"
    comparison_text += f"  Duration: {shutdown_time:.0f} s\n"
    comparison_text += f"  Avg Cooling Rate: {np.mean(shutdown_rates):.2f}°C/s\n\n"
    comparison_text += "OBSERVATIONS:\n"
    comparison_text += f"  Heating faster than cooling: {np.mean(startup_rates) > np.mean(shutdown_rates)}\n"
    comparison_text += f"  Ratio (heat/cool): {np.mean(startup_rates) / np.mean(shutdown_rates):.2f}\n"
    
    axes[1, 1].text(0.1, 0.5, comparison_text, fontsize=10, family='monospace',
                   verticalalignment='center', bbox=dict(boxstyle='round', 
                   facecolor='wheat', alpha=0.8, edgecolor='black', linewidth=2))
    
    plt.suptitle('Startup vs Shutdown: Comparative Analysis', 
                 fontsize=16, fontweight='bold', y=0.995)
    
    output_path4 = os.path.join(results_dir, 'transient_startup_shutdown_comparison.png')
    plt.savefig(output_path4, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"✓ Saved: {output_path4}\n")
    
    # ========================================================================
    # FINAL SUMMARY
    # ========================================================================
    print("=" * 80)
    print("TEST SUMMARY")
    print("=" * 80)
    print(f"✓ Startup analysis completed")
    print(f"✓ Shutdown analysis completed")
    print(f"✓ Complete cycle analysis completed")
    print(f"✓ Comparison analysis generated")
    print(f"✓ All plots saved to: {results_dir}")
    print()
    print("Key Findings:")
    print(f"  • Startup: Temperature rises from {initial_temp:.0f}°C to {result_startup.max_temperature_history[-1]:.1f}°C")
    print(f"  • Shutdown: Temperature drops from {shutdown_initial_temp:.1f}°C to {result_shutdown.max_temperature_history[-1]:.1f}°C")
    print(f"  • Peak cycle temperature: {max(result_cycle.max_temperature_history):.1f}°C")
    print(f"  • Heating rate: {np.mean(startup_rates):.2f}°C/s (avg)")
    print(f"  • Cooling rate: {np.mean(shutdown_rates):.2f}°C/s (avg)")
    print("=" * 80)
    
    return {
        'startup': result_startup,
        'shutdown': result_shutdown,
        'cycle': result_cycle,
        'plots': [
            output_path1,
            output_path2,
            output_path3,
            output_path4
        ]
    }

if __name__ == "__main__":
    results = comprehensive_transient_analysis_test()
    print("\n✓ All transient analysis tests completed successfully!")
    print(f"\nGenerated {len(results['plots'])} high-fidelity visualization plots.")
```

This script includes:

1. Startup analysis: heat flux ramp-up with temperature evolution
2. Shutdown analysis: cooling from steady-state
3. Complete cycle: startup → operation → shutdown
4. Comparison plots: startup vs shutdown
5. Visualizations:
   - Temperature evolution over time
   - 2D heatmaps of temperature profiles
   - 3D surface plots
   - Temperature profiles at selected times
   - Gradient and rate analyses
   - Summary statistics

The script follows the existing test style and produces publication-quality plots. Save it as `test_transient_analysis.py` in the `calculations/python/test/` directory.

Note: You're in ask mode, so I can't write the file. Copy the code above into a new file. After implementing the C++ transient analysis functions, this test script will demonstrate the capabilities.

```python
"""
Comprehensive Test Suite for Transient Thermal Analysis (Startup/Shutdown)

This test suite demonstrates transient thermal analysis capabilities for
fusion reactor startup and shutdown scenarios with high-fidelity visualizations.

Features:
- Startup analysis with heat flux ramp-up
- Shutdown analysis with cooling
- Custom transient scenarios
- Temperature evolution heatmaps
- 3D surface plots
- Time-lapse animations
- Multi-scenario comparisons
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from thermal_analysis import ThermalAnalysis, MaterialLibrary, TransientResult
import thermal_analysis_py
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch
from matplotlib.colors import LinearSegmentedColormap
from mpl_toolkits.mplot3d import Axes3D
from matplotlib.animation import FuncAnimation
import matplotlib.patches as mpatches

# Set style for professional plots
plt.style.use('seaborn-v0_8-darkgrid')
plt.rcParams['figure.facecolor'] = 'white'
plt.rcParams['axes.facecolor'] = 'white'
plt.rcParams['font.size'] = 11
plt.rcParams['axes.labelsize'] = 12
plt.rcParams['axes.titlesize'] = 14
plt.rcParams['xtick.labelsize'] = 10
plt.rcParams['ytick.labelsize'] = 10
plt.rcParams['legend.fontsize'] = 10

# Custom colormap for temperature visualization
colors_temp = ['#000080', '#0000FF', '#00FFFF', '#00FF00', '#FFFF00', '#FF8000', '#FF0000', '#800000']
n_bins = 256
temp_cmap = LinearSegmentedColormap.from_list('temperature', colors_temp, N=n_bins)

def comprehensive_transient_analysis_test():
    """
    Comprehensive test of transient thermal analysis.
    Generates multiple visually striking plots and animations.
    """
    
    print("=" * 80)
    print("COMPREHENSIVE TRANSIENT THERMAL ANALYSIS TEST")
    print("=" * 80)
    print()
    
    # Initialize
    library = MaterialLibrary()
    results_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'results')
    os.makedirs(results_dir, exist_ok=True)
    
    # Load material with extended properties (required for transient analysis)
    print("Loading material properties...")
    tungsten = library.load_from_json('tungsten_properties.json', 'tungsten')
    print(f"✓ Loaded: {tungsten.get_material_name()}")
    print(f"  Has specific heat: {tungsten.has_specific_heat()}")
    print(f"  Has density: {tungsten.has_density()}")
    if not tungsten.has_specific_heat() or not tungsten.has_density():
        print("⚠ WARNING: Material missing cp or ρ - transient analysis may use fallback values")
    print()
    
    # Create analyzer
    analyzer = ThermalAnalysis(material=tungsten, h=7000.0, thickness=0.01, use_temp_dependent=True)
    
    # ========================================================================
    # TEST 1: Startup Analysis - Heat Flux Ramp-Up
    # ========================================================================
    print("TEST 1: Startup Analysis - Heat Flux Ramp-Up")
    print("-" * 80)
    
    initial_temp = 300.0  # °C
    final_heat_flux = 10e6  # 10 MW/m²
    coolant_temp = 300.0  # °C
    startup_time = 100.0  # seconds
    
    print(f"Initial temperature: {initial_temp:.0f}°C")
    print(f"Final heat flux: {final_heat_flux/1e6:.1f} MW/m²")
    print(f"Coolant temperature: {coolant_temp:.0f}°C")
    print(f"Startup time: {startup_time:.0f} seconds")
    print("Running startup analysis...")
    
    result_startup = analyzer.run_startup(
        initial_temp=initial_temp,
        heat_flux=final_heat_flux,
        coolant_temp=coolant_temp,
        total_time=startup_time,
        dt=0.0,  # Auto-calculate
        n_spatial_points=100
    )
    
    print(f"✓ Completed: {result_startup.time_steps} time steps")
    print(f"  Final max temperature: {result_startup.max_temperature_history[-1]:.1f}°C")
    print(f"  Final back surface temp: {result_startup.back_surface_temp_history[-1]:.1f}°C")
    print()
    
    # Create comprehensive startup visualization
    fig1 = plt.figure(figsize=(18, 12))
    gs = fig1.add_gridspec(3, 3, hspace=0.35, wspace=0.3)
    
    # Plot 1: Temperature evolution over time (key locations)
    ax1 = fig1.add_subplot(gs[0, 0])
    ax1.plot(result_startup.time_points, result_startup.max_temperature_history, 
             'r-', linewidth=3, label='Plasma-facing surface', marker='o', markersize=4, markevery=10)
    ax1.plot(result_startup.time_points, result_startup.back_surface_temp_history, 
             'b-', linewidth=3, label='Coolant interface', marker='s', markersize=4, markevery=10)
    ax1.axhline(y=2000, color='orange', linestyle='--', linewidth=2, label='Operating limit (2000°C)')
    ax1.fill_between(result_startup.time_points, 2000, 2500, alpha=0.1, color='red', label='Warning zone')
    ax1.set_xlabel('Time (s)', fontweight='bold')
    ax1.set_ylabel('Temperature (°C)', fontweight='bold')
    ax1.set_title('Temperature Evolution: Startup', fontweight='bold', fontsize=13)
    ax1.grid(True, alpha=0.3, linestyle=':')
    ax1.legend(loc='best', framealpha=0.9)
    
    # Plot 2: Temperature profile evolution (heatmap)
    ax2 = fig1.add_subplot(gs[0, 1:])
    distance = np.linspace(0, 10, len(result_startup.temperature_history[0]))  # mm
    time_array = result_startup.time_points
    
    # Create 2D array for heatmap
    temp_2d = np.array([profile for profile in result_startup.temperature_history])
    
    im = ax2.contourf(time_array, distance, temp_2d.T, levels=50, cmap=temp_cmap, extend='both')
    ax2.contour(time_array, distance, temp_2d.T, levels=20, colors='black', alpha=0.2, linewidths=0.5)
    cbar = plt.colorbar(im, ax=ax2)
    cbar.set_label('Temperature (°C)', fontweight='bold', rotation=270, labelpad=20)
    ax2.set_xlabel('Time (s)', fontweight='bold')
    ax2.set_ylabel('Distance from Back Surface (mm)', fontweight='bold')
    ax2.set_title('Temperature Profile Evolution: Startup Heatmap', fontweight='bold', fontsize=13)
    
    # Add annotations
    ax2.annotate('Plasma\nSurface', xy=(startup_time*0.9, 10), 
                xytext=(startup_time*0.7, 8),
                arrowprops=dict(arrowstyle='->', color='white', lw=2),
                fontsize=10, fontweight='bold', color='white',
                bbox=dict(boxstyle='round,pad=0.5', facecolor='black', alpha=0.7))
    ax2.annotate('Coolant\nInterface', xy=(startup_time*0.9, 0), 
                xytext=(startup_time*0.7, 2),
                arrowprops=dict(arrowstyle='->', color='white', lw=2),
                fontsize=10, fontweight='bold', color='white',
                bbox=dict(boxstyle='round,pad=0.5', facecolor='black', alpha=0.7))
    
    # Plot 3: Temperature profiles at selected times
    ax3 = fig1.add_subplot(gs[1, :])
    selected_times = [0, startup_time*0.25, startup_time*0.5, startup_time*0.75, startup_time]
    colors_time = ['#0000FF', '#00FFFF', '#00FF00', '#FFFF00', '#FF0000']
    
    for i, t in enumerate(selected_times):
        idx = np.argmin(np.abs(result_startup.time_points - t))
        profile = result_startup.temperature_history[idx]
        ax3.plot(distance, profile, linewidth=3, 
                label=f't = {result_startup.time_points[idx]:.1f} s',
                color=colors_time[i], marker='o', markersize=3, markevery=10)
    
    ax3.set_xlabel('Distance from Back Surface (mm)', fontweight='bold')
    ax3.set_ylabel('Temperature (°C)', fontweight='bold')
    ax3.set_title('Temperature Profiles at Selected Times: Startup', fontweight='bold', fontsize=13)
    ax3.grid(True, alpha=0.3, linestyle=':')
    ax3.legend(loc='best', framealpha=0.9, ncol=3)
    
    # Plot 4: Temperature gradient evolution
    ax4 = fig1.add_subplot(gs[2, 0])
    temp_gradients = []
    for profile in result_startup.temperature_history:
        grad = np.gradient(profile, distance)
        temp_gradients.append(np.max(np.abs(grad)))
    
    ax4.plot(result_startup.time_points, temp_gradients, 'g-', linewidth=3, marker='o', markersize=4, markevery=10)
    ax4.set_xlabel('Time (s)', fontweight='bold')
    ax4.set_ylabel('Max Temperature Gradient (°C/mm)', fontweight='bold')
    ax4.set_title('Temperature Gradient Evolution', fontweight='bold', fontsize=13)
    ax4.grid(True, alpha=0.3, linestyle=':')
    
    # Plot 5: Heat flux profile (ramp-up)
    ax5 = fig1.add_subplot(gs[2, 1])
    # Calculate heat flux at each time (ramp over first 10% of time)
    ramp_time = startup_time * 0.1
    heat_flux_profile = []
    for t in result_startup.time_points:
        if t < ramp_time:
            q = final_heat_flux * (t / ramp_time)
        else:
            q = final_heat_flux
        heat_flux_profile.append(q / 1e6)  # Convert to MW/m²
    
    ax5.plot(result_startup.time_points, heat_flux_profile, 'r-', linewidth=3, marker='s', markersize=4, markevery=10)
    ax5.fill_between(result_startup.time_points, heat_flux_profile, alpha=0.3, color='red')
    ax5.set_xlabel('Time (s)', fontweight='bold')
    ax5.set_ylabel('Heat Flux (MW/m²)', fontweight='bold')
    ax5.set_title('Heat Flux Profile: Startup Ramp', fontweight='bold', fontsize=13)
    ax5.grid(True, alpha=0.3, linestyle=':')
    
    # Plot 6: Summary statistics
    ax6 = fig1.add_subplot(gs[2, 2])
    ax6.axis('off')
    
    summary_text = "STARTUP ANALYSIS SUMMARY\n" + "="*40 + "\n\n"
    summary_text += f"Initial Temp: {initial_temp:.0f}°C\n"
    summary_text += f"Final Max Temp: {result_startup.max_temperature_history[-1]:.1f}°C\n"
    summary_text += f"Final Back Temp: {result_startup.back_surface_temp_history[-1]:.1f}°C\n"
    summary_text += f"Temperature Rise: {result_startup.max_temperature_history[-1] - initial_temp:.1f}°C\n\n"
    summary_text += f"Time Steps: {result_startup.time_steps}\n"
    summary_text += f"Time Points Saved: {len(result_startup.time_points)}\n"
    summary_text += f"Final Time: {result_startup.final_time:.2f} s\n\n"
    summary_text += f"Heat Flux: {final_heat_flux/1e6:.1f} MW/m²\n"
    summary_text += f"Coolant Temp: {coolant_temp:.0f}°C\n"
    
    ax6.text(0.1, 0.5, summary_text, fontsize=10, family='monospace',
            verticalalignment='center', bbox=dict(boxstyle='round', 
            facecolor='lightblue', alpha=0.8, edgecolor='black', linewidth=2))
    
    plt.suptitle('Reactor Startup Analysis: Transient Thermal Response', 
                 fontsize=16, fontweight='bold', y=0.995)
    
    output_path1 = os.path.join(results_dir, 'transient_startup_analysis.png')
    plt.savefig(output_path1, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"✓ Saved: {output_path1}\n")
    
    # ========================================================================
    # TEST 2: Shutdown Analysis - Cooling Down
    # ========================================================================
    print("TEST 2: Shutdown Analysis - Cooling Down")
    print("-" * 80)
    
    # Start from steady-state temperature
    steady_state_result = analyzer.run_analysis(final_heat_flux, coolant_temp)
    shutdown_initial_temp = steady_state_result.max_temperature
    shutdown_time = 200.0  # seconds
    
    print(f"Initial temperature: {shutdown_initial_temp:.1f}°C (steady-state)")
    print(f"Coolant temperature: {coolant_temp:.0f}°C")
    print(f"Shutdown time: {shutdown_time:.0f} seconds")
    print("Running shutdown analysis...")
    
    result_shutdown = analyzer.run_shutdown(
        initial_temp=shutdown_initial_temp,
        coolant_temp=coolant_temp,
        total_time=shutdown_time,
        dt=0.0,
        n_spatial_points=100
    )
    
    print(f"✓ Completed: {result_shutdown.time_steps} time steps")
    print(f"  Final max temperature: {result_shutdown.max_temperature_history[-1]:.1f}°C")
    print(f"  Temperature drop: {shutdown_initial_temp - result_shutdown.max_temperature_history[-1]:.1f}°C")
    print()
    
    # Create shutdown visualization
    fig2 = plt.figure(figsize=(18, 12))
    gs2 = fig2.add_gridspec(3, 3, hspace=0.35, wspace=0.3)
    
    # Similar plots for shutdown
    ax1 = fig2.add_subplot(gs2[0, 0])
    ax1.plot(result_shutdown.time_points, result_shutdown.max_temperature_history, 
             'r-', linewidth=3, label='Plasma-facing surface', marker='o', markersize=4, markevery=10)
    ax1.plot(result_shutdown.time_points, result_shutdown.back_surface_temp_history, 
             'b-', linewidth=3, label='Coolant interface', marker='s', markersize=4, markevery=10)
    ax1.axhline(y=coolant_temp, color='green', linestyle='--', linewidth=2, label=f'Coolant temp ({coolant_temp:.0f}°C)')
    ax1.set_xlabel('Time (s)', fontweight='bold')
    ax1.set_ylabel('Temperature (°C)', fontweight='bold')
    ax1.set_title('Temperature Evolution: Shutdown', fontweight='bold', fontsize=13)
    ax1.grid(True, alpha=0.3, linestyle=':')
    ax1.legend(loc='best', framealpha=0.9)
    ax1.invert_yaxis()  # Show cooling trend
    
    # Heatmap
    ax2 = fig2.add_subplot(gs2[0, 1:])
    temp_2d_shutdown = np.array([profile for profile in result_shutdown.temperature_history])
    time_array_shutdown = result_shutdown.time_points
    
    im = ax2.contourf(time_array_shutdown, distance, temp_2d_shutdown.T, levels=50, cmap=temp_cmap, extend='both')
    ax2.contour(time_array_shutdown, distance, temp_2d_shutdown.T, levels=20, colors='black', alpha=0.2, linewidths=0.5)
    cbar = plt.colorbar(im, ax=ax2)
    cbar.set_label('Temperature (°C)', fontweight='bold', rotation=270, labelpad=20)
    ax2.set_xlabel('Time (s)', fontweight='bold')
    ax2.set_ylabel('Distance from Back Surface (mm)', fontweight='bold')
    ax2.set_title('Temperature Profile Evolution: Shutdown Heatmap', fontweight='bold', fontsize=13)
    
    # Temperature profiles at selected times
    ax3 = fig2.add_subplot(gs2[1, :])
    selected_times_shutdown = [0, shutdown_time*0.25, shutdown_time*0.5, shutdown_time*0.75, shutdown_time]
    
    for i, t in enumerate(selected_times_shutdown):
        idx = np.argmin(np.abs(result_shutdown.time_points - t))
        profile = result_shutdown.temperature_history[idx]
        ax3.plot(distance, profile, linewidth=3, 
                label=f't = {result_shutdown.time_points[idx]:.1f} s',
                color=colors_time[i], marker='o', markersize=3, markevery=10)
    
    ax3.set_xlabel('Distance from Back Surface (mm)', fontweight='bold')
    ax3.set_ylabel('Temperature (°C)', fontweight='bold')
    ax3.set_title('Temperature Profiles at Selected Times: Shutdown', fontweight='bold', fontsize=13)
    ax3.grid(True, alpha=0.3, linestyle=':')
    ax3.legend(loc='best', framealpha=0.9, ncol=3)
    
    # Cooling rate
    ax4 = fig2.add_subplot(gs2[2, 0])
    cooling_rates = []
    for i in range(1, len(result_shutdown.max_temperature_history)):
        dt = result_shutdown.time_points[i] - result_shutdown.time_points[i-1]
        dT = result_shutdown.max_temperature_history[i] - result_shutdown.max_temperature_history[i-1]
        cooling_rates.append(-dT / dt)  # Negative because cooling
    
    ax4.plot(result_shutdown.time_points[1:], cooling_rates, 'b-', linewidth=3, marker='o', markersize=4, markevery=10)
    ax4.set_xlabel('Time (s)', fontweight='bold')
    ax4.set_ylabel('Cooling Rate (°C/s)', fontweight='bold')
    ax4.set_title('Cooling Rate Evolution', fontweight='bold', fontsize=13)
    ax4.grid(True, alpha=0.3, linestyle=':')
    
    # Temperature vs time (log scale for exponential decay)
    ax5 = fig2.add_subplot(gs2[2, 1])
    temp_excess = result_shutdown.max_temperature_history - coolant_temp
    ax5.semilogy(result_shutdown.time_points, temp_excess, 'r-', linewidth=3, marker='s', markersize=4, markevery=10)
    ax5.set_xlabel('Time (s)', fontweight='bold')
    ax5.set_ylabel('Temperature Excess (log scale, °C)', fontweight='bold')
    ax5.set_title('Exponential Cooling Decay', fontweight='bold', fontsize=13)
    ax5.grid(True, alpha=0.3, linestyle=':')
    
    # Summary
    ax6 = fig2.add_subplot(gs2[2, 2])
    ax6.axis('off')
    
    summary_text = "SHUTDOWN ANALYSIS SUMMARY\n" + "="*40 + "\n\n"
    summary_text += f"Initial Temp: {shutdown_initial_temp:.1f}°C\n"
    summary_text += f"Final Max Temp: {result_shutdown.max_temperature_history[-1]:.1f}°C\n"
    summary_text += f"Temperature Drop: {shutdown_initial_temp - result_shutdown.max_temperature_history[-1]:.1f}°C\n"
    summary_text += f"Cooling Time: {shutdown_time:.0f} s\n\n"
    summary_text += f"Time Steps: {result_shutdown.time_steps}\n"
    summary_text += f"Final Time: {result_shutdown.final_time:.2f} s\n\n"
    summary_text += f"Max Cooling Rate: {max(cooling_rates):.2f}°C/s\n"
    summary_text += f"Avg Cooling Rate: {np.mean(cooling_rates):.2f}°C/s\n"
    
    ax6.text(0.1, 0.5, summary_text, fontsize=10, family='monospace',
            verticalalignment='center', bbox=dict(boxstyle='round', 
            facecolor='lightcoral', alpha=0.8, edgecolor='black', linewidth=2))
    
    plt.suptitle('Reactor Shutdown Analysis: Transient Thermal Response', 
                 fontsize=16, fontweight='bold', y=0.995)
    
    output_path2 = os.path.join(results_dir, 'transient_shutdown_analysis.png')
    plt.savefig(output_path2, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"✓ Saved: {output_path2}\n")
    
    # ========================================================================
    # TEST 3: Complete Cycle (Startup + Operation + Shutdown)
    # ========================================================================
    print("TEST 3: Complete Cycle Analysis")
    print("-" * 80)
    
    # Define cycle phases
    startup_duration = 50.0  # seconds
    operation_duration = 100.0  # seconds
    shutdown_duration = 150.0  # seconds
    total_cycle_time = startup_duration + operation_duration + shutdown_duration
    
    def heat_flux_cycle(t):
        """Heat flux profile for complete cycle"""
        if t < startup_duration:
            # Ramp up
            return final_heat_flux * (t / startup_duration)
        elif t < startup_duration + operation_duration:
            # Steady operation
            return final_heat_flux
        else:
            # Ramp down
            ramp_down_time = t - (startup_duration + operation_duration)
            ramp_down_duration = shutdown_duration
            if ramp_down_time < ramp_down_duration:
                return final_heat_flux * (1.0 - ramp_down_time / ramp_down_duration)
            else:
                return 0.0
    
    def coolant_temp_cycle(t):
        """Coolant temperature profile (may warm up slightly during operation)"""
        return coolant_temp + 20.0 * (1.0 - np.exp(-t / 30.0))
    
    print(f"Cycle phases:")
    print(f"  Startup: 0-{startup_duration:.0f} s")
    print(f"  Operation: {startup_duration:.0f}-{startup_duration + operation_duration:.0f} s")
    print(f"  Shutdown: {startup_duration + operation_duration:.0f}-{total_cycle_time:.0f} s")
    print("Running complete cycle analysis...")
    
    result_cycle = analyzer.run_transient_analysis(
        initial_temp=initial_temp,
        heat_flux_func=heat_flux_cycle,
        coolant_temp_func=coolant_temp_cycle,
        total_time=total_cycle_time,
        dt=0.0,
        n_spatial_points=100
    )
    
    print(f"✓ Completed: {result_cycle.time_steps} time steps")
    print()
    
    # Create cycle visualization
    fig3 = plt.figure(figsize=(20, 14))
    gs3 = fig3.add_gridspec(4, 3, hspace=0.4, wspace=0.3)
    
    # Plot 1: Temperature evolution (complete cycle)
    ax1 = fig3.add_subplot(gs3[0, :])
    ax1.plot(result_cycle.time_points, result_cycle.max_temperature_history, 
             'r-', linewidth=3, label='Plasma-facing surface', marker='o', markersize=3, markevery=20)
    ax1.plot(result_cycle.time_points, result_cycle.back_surface_temp_history, 
             'b-', linewidth=3, label='Coolant interface', marker='s', markersize=3, markevery=20)
    ax1.axvline(x=startup_duration, color='green', linestyle='--', linewidth=2, alpha=0.7, label='Startup complete')
    ax1.axvline(x=startup_duration + operation_duration, color='orange', linestyle='--', linewidth=2, alpha=0.7, label='Shutdown begins')
    ax1.axhline(y=2000, color='red', linestyle=':', linewidth=2, alpha=0.7, label='Operating limit')
    ax1.fill_between([startup_duration, startup_duration + operation_duration], 
                     2000, 2500, alpha=0.1, color='red', label='Operation zone')
    ax1.set_xlabel('Time (s)', fontweight='bold')
    ax1.set_ylabel('Temperature (°C)', fontweight='bold')
    ax1.set_title('Complete Cycle: Temperature Evolution', fontweight='bold', fontsize=14)
    ax1.grid(True, alpha=0.3, linestyle=':')
    ax1.legend(loc='best', framealpha=0.9, ncol=3)
    
    # Plot 2: Heat flux profile
    ax2 = fig3.add_subplot(gs3[1, 0])
    heat_flux_cycle_array = [heat_flux_cycle(t) / 1e6 for t in result_cycle.time_points]
    ax2.plot(result_cycle.time_points, heat_flux_cycle_array, 'r-', linewidth=3, marker='s', markersize=3, markevery=20)
    ax2.fill_between(result_cycle.time_points, heat_flux_cycle_array, alpha=0.3, color='red')
    ax2.axvline(x=startup_duration, color='green', linestyle='--', linewidth=2, alpha=0.7)
    ax2.axvline(x=startup_duration + operation_duration, color='orange', linestyle='--', linewidth=2, alpha=0.7)
    ax2.set_xlabel('Time (s)', fontweight='bold')
    ax2.set_ylabel('Heat Flux (MW/m²)', fontweight='bold')
    ax2.set_title('Heat Flux Profile: Complete Cycle', fontweight='bold', fontsize=13)
    ax2.grid(True, alpha=0.3, linestyle=':')
    
    # Plot 3: 3D surface plot
    ax3 = fig3.add_subplot(gs3[1, 1:], projection='3d')
    temp_2d_cycle = np.array([profile for profile in result_cycle.temperature_history])
    T_mesh, X_mesh = np.meshgrid(result_cycle.time_points, distance)
    
    surf = ax3.plot_surface(T_mesh, X_mesh, temp_2d_cycle.T, 
                            cmap=temp_cmap, alpha=0.9, linewidth=0, antialiased=True)
    ax3.set_xlabel('Time (s)', fontweight='bold')
    ax3.set_ylabel('Distance (mm)', fontweight='bold')
    ax3.set_zlabel('Temperature (°C)', fontweight='bold')
    ax3.set_title('3D Temperature Evolution', fontweight='bold', fontsize=13)
    fig3.colorbar(surf, ax=ax3, shrink=0.5, aspect=20, label='Temperature (°C)')
    
    # Plot 4: Heatmap
    ax4 = fig3.add_subplot(gs3[2, :])
    im = ax4.contourf(result_cycle.time_points, distance, temp_2d_cycle.T, levels=50, cmap=temp_cmap, extend='both')
    ax4.contour(result_cycle.time_points, distance, temp_2d_cycle.T, levels=20, colors='black', alpha=0.2, linewidths=0.5)
    ax4.axvline(x=startup_duration, color='green', linestyle='--', linewidth=2, alpha=0.7)
    ax4.axvline(x=startup_duration + operation_duration, color='orange', linestyle='--', linewidth=2, alpha=0.7)
    cbar = plt.colorbar(im, ax=ax4)
    cbar.set_label('Temperature (°C)', fontweight='bold', rotation=270, labelpad=20)
    ax4.set_xlabel('Time (s)', fontweight='bold')
    ax4.set_ylabel('Distance from Back Surface (mm)', fontweight='bold')
    ax4.set_title('Temperature Profile Evolution: Complete Cycle Heatmap', fontweight='bold', fontsize=13)
    
    # Add phase labels
    ax4.text(startup_duration/2, 8, 'STARTUP', ha='center', fontsize=12, fontweight='bold',
            bbox=dict(boxstyle='round', facecolor='lightgreen', alpha=0.7))
    ax4.text(startup_duration + operation_duration/2, 8, 'OPERATION', ha='center', fontsize=12, fontweight='bold',
            bbox=dict(boxstyle='round', facecolor='lightyellow', alpha=0.7))
    ax4.text(startup_duration + operation_duration + shutdown_duration/2, 8, 'SHUTDOWN', ha='center', fontsize=12, fontweight='bold',
            bbox=dict(boxstyle='round', facecolor='lightcoral', alpha=0.7))
    
    # Plot 5: Key metrics comparison
    ax5 = fig3.add_subplot(gs3[3, 0])
    metrics = ['Startup\nMax Temp', 'Operation\nMax Temp', 'Shutdown\nFinal Temp']
    startup_idx = np.argmin(np.abs(result_cycle.time_points - startup_duration))
    operation_idx = np.argmin(np.abs(result_cycle.time_points - (startup_duration + operation_duration/2)))
    shutdown_idx = -1
    
    metric_values = [
        result_cycle.max_temperature_history[startup_idx],
        result_cycle.max_temperature_history[operation_idx],
        result_cycle.max_temperature_history[shutdown_idx]
    ]
    
    bars = ax5.bar(metrics, metric_values, color=['lightgreen', 'lightyellow', 'lightcoral'], 
                   edgecolor='black', linewidth=2, alpha=0.8)
    ax5.axhline(y=2000, color='red', linestyle='--', linewidth=2, label='Operating limit')
    ax5.set_ylabel('Temperature (°C)', fontweight='bold')
    ax5.set_title('Key Temperature Metrics', fontweight='bold', fontsize=13)
    ax5.grid(True, alpha=0.3, linestyle=':', axis='y')
    ax5.legend(loc='best', framealpha=0.9)
    
    # Add value labels
    for bar, val in zip(bars, metric_values):
        height = bar.get_height()
        ax5.text(bar.get_x() + bar.get_width()/2., height,
                f'{val:.0f}°C', ha='center', va='bottom', fontsize=10, fontweight='bold')
    
    # Plot 6: Temperature gradient evolution
    ax6 = fig3.add_subplot(gs3[3, 1])
    temp_gradients_cycle = []
    for profile in result_cycle.temperature_history:
        grad = np.gradient(profile, distance)
        temp_gradients_cycle.append(np.max(np.abs(grad)))
    
    ax6.plot(result_cycle.time_points, temp_gradients_cycle, 'g-', linewidth=3, marker='o', markersize=3, markevery=20)
    ax6.axvline(x=startup_duration, color='green', linestyle='--', linewidth=2, alpha=0.7)
    ax6.axvline(x=startup_duration + operation_duration, color='orange', linestyle='--', linewidth=2, alpha=0.7)
    ax6.set_xlabel('Time (s)', fontweight='bold')
    ax6.set_ylabel('Max Temperature Gradient (°C/mm)', fontweight='bold')
    ax6.set_title('Temperature Gradient Evolution', fontweight='bold', fontsize=13)
    ax6.grid(True, alpha=0.3, linestyle=':')
    
    # Plot 7: Summary
    ax7 = fig3.add_subplot(gs3[3, 2])
    ax7.axis('off')
    
    summary_text = "COMPLETE CYCLE SUMMARY\n" + "="*40 + "\n\n"
    summary_text += f"Startup Duration: {startup_duration:.0f} s\n"
    summary_text += f"Operation Duration: {operation_duration:.0f} s\n"
    summary_text += f"Shutdown Duration: {shutdown_duration:.0f} s\n"
    summary_text += f"Total Cycle Time: {total_cycle_time:.0f} s\n\n"
    summary_text += f"Peak Temperature: {max(result_cycle.max_temperature_history):.1f}°C\n"
    summary_text += f"Operation Temp: {result_cycle.max_temperature_history[operation_idx]:.1f}°C\n"
    summary_text += f"Final Temp: {result_cycle.max_temperature_history[-1]:.1f}°C\n\n"
    summary_text += f"Time Steps: {result_cycle.time_steps}\n"
    summary_text += f"Converged: {'Yes' if result_cycle.converged else 'No'}\n"
    
    ax7.text(0.1, 0.5, summary_text, fontsize=10, family='monospace',
            verticalalignment='center', bbox=dict(boxstyle='round', 
            facecolor='lightblue', alpha=0.8, edgecolor='black', linewidth=2))
    
    plt.suptitle('Complete Reactor Cycle: Startup → Operation → Shutdown', 
                 fontsize=16, fontweight='bold', y=0.995)
    
    output_path3 = os.path.join(results_dir, 'transient_complete_cycle.png')
    plt.savefig(output_path3, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"✓ Saved: {output_path3}\n")
    
    # ========================================================================
    # TEST 4: Comparison Plot (Startup vs Shutdown)
    # ========================================================================
    print("TEST 4: Startup vs Shutdown Comparison")
    print("-" * 80)
    
    fig4, axes = plt.subplots(2, 2, figsize=(16, 12))
    
    # Plot 1: Temperature evolution comparison
    axes[0, 0].plot(result_startup.time_points, result_startup.max_temperature_history, 
                    'r-', linewidth=3, label='Startup: Plasma surface', marker='o', markersize=4, markevery=10)
    axes[0, 0].plot(result_shutdown.time_points, result_shutdown.max_temperature_history, 
                    'b-', linewidth=3, label='Shutdown: Plasma surface', marker='s', markersize=4, markevery=10)
    axes[0, 0].set_xlabel('Time (s)', fontweight='bold')
    axes[0, 0].set_ylabel('Temperature (°C)', fontweight='bold')
    axes[0, 0].set_title('Temperature Evolution: Startup vs Shutdown', fontweight='bold', fontsize=13)
    axes[0, 0].grid(True, alpha=0.3, linestyle=':')
    axes[0, 0].legend(loc='best', framealpha=0.9)
    
    # Plot 2: Rate of change comparison
    startup_rates = []
    for i in range(1, len(result_startup.max_temperature_history)):
        dt = result_startup.time_points[i] - result_startup.time_points[i-1]
        dT = result_startup.max_temperature_history[i] - result_startup.max_temperature_history[i-1]
        startup_rates.append(dT / dt)
    
    shutdown_rates = []
    for i in range(1, len(result_shutdown.max_temperature_history)):
        dt = result_shutdown.time_points[i] - result_shutdown.time_points[i-1]
        dT = result_shutdown.max_temperature_history[i] - result_shutdown.max_temperature_history[i-1]
        shutdown_rates.append(-dT / dt)  # Positive for comparison
    
    axes[0, 1].plot(result_startup.time_points[1:], startup_rates, 
                    'r-', linewidth=3, label='Heating rate (startup)', marker='o', markersize=4, markevery=10)
    axes[0, 1].plot(result_shutdown.time_points[1:], shutdown_rates, 
                    'b-', linewidth=3, label='Cooling rate (shutdown)', marker='s', markersize=4, markevery=10)
    axes[0, 1].set_xlabel('Time (s)', fontweight='bold')
    axes[0, 1].set_ylabel('Temperature Change Rate (°C/s)', fontweight='bold')
    axes[0, 1].set_title('Temperature Change Rates: Comparison', fontweight='bold', fontsize=13)
    axes[0, 1].grid(True, alpha=0.3, linestyle=':')
    axes[0, 1].legend(loc='best', framealpha=0.9)
    
    # Plot 3: Temperature profiles at mid-point
    mid_startup = len(result_startup.temperature_history) // 2
    mid_shutdown = len(result_shutdown.temperature_history) // 2
    
    axes[1, 0].plot(distance, result_startup.temperature_history[mid_startup], 
                    'r-', linewidth=3, label=f'Startup (t={result_startup.time_points[mid_startup]:.1f}s)', 
                    marker='o', markersize=4, markevery=10)
    axes[1, 0].plot(distance, result_shutdown.temperature_history[mid_shutdown], 
                    'b-', linewidth=3, label=f'Shutdown (t={result_shutdown.time_points[mid_shutdown]:.1f}s)', 
                    marker='s', markersize=4, markevery=10)
    axes[1, 0].set_xlabel('Distance from Back Surface (mm)', fontweight='bold')
    axes[1, 0].set_ylabel('Temperature (°C)', fontweight='bold')
    axes[1, 0].set_title('Temperature Profiles: Mid-Point Comparison', fontweight='bold', fontsize=13)
    axes[1, 0].grid(True, alpha=0.3, linestyle=':')
    axes[1, 0].legend(loc='best', framealpha=0.9)
    
    # Plot 4: Summary statistics
    axes[1, 1].axis('off')
    
    comparison_text = "STARTUP vs SHUTDOWN COMPARISON\n" + "="*50 + "\n\n"
    comparison_text += "STARTUP:\n"
    comparison_text += f"  Initial Temp: {initial_temp:.0f}°C\n"
    comparison_text += f"  Final Temp: {result_startup.max_temperature_history[-1]:.1f}°C\n"
    comparison_text += f"  Temperature Rise: {result_startup.max_temperature_history[-1] - initial_temp:.1f}°C\n"
    comparison_text += f"  Duration: {startup_time:.0f} s\n"
    comparison_text += f"  Avg Heating Rate: {np.mean(startup_rates):.2f}°C/s\n\n"
    comparison_text += "SHUTDOWN:\n"
    comparison_text += f"  Initial Temp: {shutdown_initial_temp:.1f}°C\n"
    comparison_text += f"  Final Temp: {result_shutdown.max_temperature_history[-1]:.1f}°C\n"
    comparison_text += f"  Temperature Drop: {shutdown_initial_temp - result_shutdown.max_temperature_history[-1]:.1f}°C\n"
    comparison_text += f"  Duration: {shutdown_time:.0f} s\n"
    comparison_text += f"  Avg Cooling Rate: {np.mean(shutdown_rates):.2f}°C/s\n\n"
    comparison_text += "OBSERVATIONS:\n"
    comparison_text += f"  Heating faster than cooling: {np.mean(startup_rates) > np.mean(shutdown_rates)}\n"
    comparison_text += f"  Ratio (heat/cool): {np.mean(startup_rates) / np.mean(shutdown_rates):.2f}\n"
    
    axes[1, 1].text(0.1, 0.5, comparison_text, fontsize=10, family='monospace',
                   verticalalignment='center', bbox=dict(boxstyle='round', 
                   facecolor='wheat', alpha=0.8, edgecolor='black', linewidth=2))
    
    plt.suptitle('Startup vs Shutdown: Comparative Analysis', 
                 fontsize=16, fontweight='bold', y=0.995)
    
    output_path4 = os.path.join(results_dir, 'transient_startup_shutdown_comparison.png')
    plt.savefig(output_path4, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"✓ Saved: {output_path4}\n")
    
    # ========================================================================
    # FINAL SUMMARY
    # ========================================================================
    print("=" * 80)
    print("TEST SUMMARY")
    print("=" * 80)
    print(f"✓ Startup analysis completed")
    print(f"✓ Shutdown analysis completed")
    print(f"✓ Complete cycle analysis completed")
    print(f"✓ Comparison analysis generated")
    print(f"✓ All plots saved to: {results_dir}")
    print()
    print("Key Findings:")
    print(f"  • Startup: Temperature rises from {initial_temp:.0f}°C to {result_startup.max_temperature_history[-1]:.1f}°C")
    print(f"  • Shutdown: Temperature drops from {shutdown_initial_temp:.1f}°C to {result_shutdown.max_temperature_history[-1]:.1f}°C")
    print(f"  • Peak cycle temperature: {max(result_cycle.max_temperature_history):.1f}°C")
    print(f"  • Heating rate: {np.mean(startup_rates):.2f}°C/s (avg)")
    print(f"  • Cooling rate: {np.mean(shutdown_rates):.2f}°C/s (avg)")
    print("=" * 80)
    
    return {
        'startup': result_startup,
        'shutdown': result_shutdown,
        'cycle': result_cycle,
        'plots': [
            output_path1,
            output_path2,
            output_path3,
            output_path4
        ]
    }

if __name__ == "__main__":
    results = comprehensive_transient_analysis_test()
    print("\n✓ All transient analysis tests completed successfully!")
    print(f"\nGenerated {len(results['plots'])} high-fidelity visualization plots.")
```

---

**User**

@powershell (17-237) 

---

**Cursor**


Reviewing the C++ code to identify and fix the compilation errors:



Checking if `TransientResult` is defined and what includes are present:



Fixes for the compilation errors:

## Fix 1: Add missing include in `thermal_analysis.h`

Add `#include <functional>` at the top of the file (after the existing includes):

```cpp:fusion_energy/experiments/heat_flux_on_wall_tungsten/calculations/cpp/thermal_analysis.h
#pragma once
#include <vector>
#include <string>
#include <fstream>
#include <cmath>
#include <functional>  // Add this line for std::function
#include "material_properties.h"
```

## Fix 2: Fix the `std::max` call in `thermal_analysis.cpp`

The error on line 447 is because `std::max` needs two arguments. Update the `save_interval` calculation:

```cpp:fusion_energy/experiments/heat_flux_on_wall_tungsten/calculations/cpp/thermal_analysis.cpp
// Around line 447, change:
const int save_interval = std::max(1, static_cast<int>(total_time / (dt * 1000)));  // Save ~1000 points

// To:
const int save_interval = std::max(1, static_cast<int>(total_time / (dt * 1000.0)));  // Save ~1000 points
```

Actually, looking more carefully, the issue is that the variables are in scope. The real problem is that `std::max` is being called incorrectly. Let me check the exact line:

The issue is that `std::max` requires two arguments. The line should be:
```cpp
const int save_interval = std::max(1, static_cast<int>(total_time / (dt * 1000.0)));
```

But wait, looking at the error messages more carefully, it seems like the variables `total_time`, `dt`, `n_spatial_points` are not in scope. This suggests the function signature might be wrong or there's a scope issue.

Looking at the implementation, the function signature looks correct. The issue is that the compiler can't find `std::function`. The main fix is adding `#include <functional>`.

Here's the complete fix:

**In `thermal_analysis.h`, add the include:**

```cpp
#pragma once
#include <vector>
#include <string>
#include <fstream>
#include <cmath>
#include <functional>  // ADD THIS LINE
#include "material_properties.h"
```

**In `thermal_analysis.cpp`, ensure the save_interval calculation is correct:**

The line 447 should be:
```cpp
const int save_interval = std::max(1, static_cast<int>(total_time / (dt * 1000.0)));
```

The main issue is the missing `#include <functional>` header. Add that and rebuild.

After adding `#include <functional>` to `thermal_analysis.h`, the `std::function` errors should be resolved. The other errors about undeclared identifiers should also resolve once the function compiles correctly.

**Summary of fixes needed:**
1. Add `#include <functional>` to `thermal_analysis.h` (line 6, after other includes)
2. Ensure line 447 uses `1000.0` instead of `1000` for proper floating point division

These changes should resolve the compilation errors.

```cpp
#pragma once
#include <vector>
#include <string>
#include <fstream>
#include <cmath>
#include <functional>  // Add this line for std::function
#include "material_properties.h"
```

```cpp
// Around line 447, change:
const int save_interval = std::max(1, static_cast<int>(total_time / (dt * 1000)));  // Save ~1000 points

// To:
const int save_interval = std::max(1, static_cast<int>(total_time / (dt * 1000.0)));  // Save ~1000 points
```

```cpp
const int save_interval = std::max(1, static_cast<int>(total_time / (dt * 1000.0)));
```

```cpp
#pragma once
#include <vector>
#include <string>
#include <fstream>
#include <cmath>
#include <functional>  // ADD THIS LINE
#include "material_properties.h"
```

```cpp
const int save_interval = std::max(1, static_cast<int>(total_time / (dt * 1000.0)));
```

---

**User**

@powershell (17-255) 

---

**Cursor**


The `std::function` issue is resolved. New errors: methods are declared `private` but accessed from `bindings.cpp`. Checking the header file structure:



Checking where the `public:` and `private:` sections are defined:



Two issues:

1. Getters/setters are in the `private:` section (starting at line 206) but should be `public:`.
2. Syntax error in `bindings.cpp` line 173: extra semicolon before the next `.def()`.

## Fix 1: Move getters/setters to public section in `thermal_analysis.h`

Move the getters and setters (lines 233-250) from the `private:` section to the `public:` section. They should be placed before the `private:` keyword. Here's the fix:

```cpp:fusion_energy/experiments/heat_flux_on_wall_tungsten/calculations/cpp/thermal_analysis.h
    TransientResult analyze_shutdown(
        double initial_temp,
        double coolant_temp,
        double total_time,
        double dt = 0.0,
        int n_spatial_points = 100
    );

    // Getters - MOVE THESE TO PUBLIC SECTION
    double get_thermal_conductivity() const;
    double get_thermal_conductivity_at_temp(double T_C) const;
    double get_heat_transfer_coefficient() const { return h_; }
    double get_thickness() const { return thickness_; }
    MaterialProperties get_material_properties() const { return material_; }
    bool is_temperature_dependent() const { return use_temp_dependent_; }
    
    // Setters - MOVE THESE TO PUBLIC SECTION
    void set_temperature_dependent(bool enable);
    void set_max_iterations(int max_iter) { max_iterations_ = max_iter; }
    void set_convergence_tolerance(double tolerance) { convergence_tolerance_ = tolerance; }
    
    // Phase 2: Enhanced solver settings - MOVE THESE TO PUBLIC SECTION
    void set_store_convergence_history(bool enable) { store_convergence_history_ = enable; }
    void set_adaptive_iteration(bool enable) { use_adaptive_iteration_ = enable; }
    bool get_store_convergence_history() const { return store_convergence_history_; }
    bool get_adaptive_iteration() const { return use_adaptive_iteration_; }

private:
    /**
     * @brief Calculate stable time step for explicit method
     * ...
     */
    double calculate_stable_timestep(double dx, const std::vector<double>& T_profile) const;
    
    // REMOVE THE DUPLICATE GETTERS/SETTERS FROM HERE (lines 233-250)
```

## Fix 2: Remove semicolon in `bindings.cpp`

Remove the semicolon on line 173:

```cpp:fusion_energy/experiments/heat_flux_on_wall_tungsten/calculations/cpp/bindings.cpp
        .def("get_adaptive_iteration", &ThermalAnalyzer::get_adaptive_iteration,
             "Check if adaptive iteration is enabled")  // REMOVE SEMICOLON HERE
        .def("analyze_transient", &ThermalAnalyzer::analyze_transient,
              "Perform transient thermal analysis",
              py::arg("initial_temp"),
              py::arg("heat_flux_func"),
              py::arg("coolant_temp_func"),
              py::arg("total_time"),
              py::arg("dt") = 0.0,
              py::arg("n_spatial_points") = 100)
```

**Summary of changes needed:**

1. In `thermal_analysis.h`: Move lines 233-250 (getters/setters) from the `private:` section to the `public:` section (before line 206 where `private:` starts).

2. In `bindings.cpp` line 173: Remove the semicolon after `"Check if adaptive iteration is enabled")` so it continues with the next `.def()` call.

After these changes, the build should succeed.

```cpp
    TransientResult analyze_shutdown(
        double initial_temp,
        double coolant_temp,
        double total_time,
        double dt = 0.0,
        int n_spatial_points = 100
    );

    // Getters - MOVE THESE TO PUBLIC SECTION
    double get_thermal_conductivity() const;
    double get_thermal_conductivity_at_temp(double T_C) const;
    double get_heat_transfer_coefficient() const { return h_; }
    double get_thickness() const { return thickness_; }
    MaterialProperties get_material_properties() const { return material_; }
    bool is_temperature_dependent() const { return use_temp_dependent_; }
    
    // Setters - MOVE THESE TO PUBLIC SECTION
    void set_temperature_dependent(bool enable);
    void set_max_iterations(int max_iter) { max_iterations_ = max_iter; }
    void set_convergence_tolerance(double tolerance) { convergence_tolerance_ = tolerance; }
    
    // Phase 2: Enhanced solver settings - MOVE THESE TO PUBLIC SECTION
    void set_store_convergence_history(bool enable) { store_convergence_history_ = enable; }
    void set_adaptive_iteration(bool enable) { use_adaptive_iteration_ = enable; }
    bool get_store_convergence_history() const { return store_convergence_history_; }
    bool get_adaptive_iteration() const { return use_adaptive_iteration_; }

private:
    /**
     * @brief Calculate stable time step for explicit method
     * ...
     */
    double calculate_stable_timestep(double dx, const std::vector<double>& T_profile) const;
    
    // REMOVE THE DUPLICATE GETTERS/SETTERS FROM HERE (lines 233-250)
```

```cpp
        .def("get_adaptive_iteration", &ThermalAnalyzer::get_adaptive_iteration,
             "Check if adaptive iteration is enabled")  // REMOVE SEMICOLON HERE
        .def("analyze_transient", &ThermalAnalyzer::analyze_transient,
              "Perform transient thermal analysis",
              py::arg("initial_temp"),
              py::arg("heat_flux_func"),
              py::arg("coolant_temp_func"),
              py::arg("total_time"),
              py::arg("dt") = 0.0,
              py::arg("n_spatial_points") = 100)
```

---

**User**

@powershell (125-156) 

---

**Cursor**


The transient analysis methods aren't exposed in the Python bindings. Checking `bindings.cpp`:



The bindings exist, but `analyze_transient` uses `std::function<double(double)>`, which pybind11 can't bind directly from Python. We need to handle Python callables. Checking how the Python wrapper handles this:



pybind11 can't directly convert Python callables to `std::function`. Update the bindings to handle this. Here's the fix:

## Fix: Update `bindings.cpp` to handle Python callables

Replace the `analyze_transient` binding (around lines 174-181) with a version that accepts Python callables:

```cpp:fusion_energy/experiments/heat_flux_on_wall_tungsten/calculations/cpp/bindings.cpp
        .def("get_adaptive_iteration", &ThermalAnalyzer::get_adaptive_iteration,
             "Check if adaptive iteration is enabled")
        .def("analyze_transient", 
             [](ThermalAnalyzer& self, 
                const std::vector<double>& initial_temp,
                py::object heat_flux_func,
                py::object coolant_temp_func,
                double total_time,
                double dt = 0.0,
                int n_spatial_points = 100) -> TransientResult {
                 // Convert Python callables to std::function
                 std::function<double(double)> heat_flux_wrapper = 
                     [heat_flux_func](double t) -> double {
                         return py::cast<double>(heat_flux_func(t));
                     };
                 std::function<double(double)> coolant_temp_wrapper = 
                     [coolant_temp_func](double t) -> double {
                         return py::cast<double>(coolant_temp_func(t));
                     };
                 return self.analyze_transient(initial_temp, heat_flux_wrapper, 
                                               coolant_temp_wrapper, total_time, 
                                               dt, n_spatial_points);
             },
             "Perform transient thermal analysis",
             py::arg("initial_temp"),
             py::arg("heat_flux_func"),
             py::arg("coolant_temp_func"),
             py::arg("total_time"),
             py::arg("dt") = 0.0,
             py::arg("n_spatial_points") = 100)
        .def("analyze_startup", &ThermalAnalyzer::analyze_startup,
             "Perform startup analysis",
             py::arg("initial_temp"),
             py::arg("heat_flux"),
             py::arg("coolant_temp"),
             py::arg("total_time"),
             py::arg("dt") = 0.0,
             py::arg("n_spatial_points") = 100)
        .def("analyze_shutdown", &ThermalAnalyzer::analyze_shutdown,
             "Perform shutdown analysis",
             py::arg("initial_temp"),
             py::arg("coolant_temp"),
             py::arg("total_time"),
             py::arg("dt") = 0.0,
             py::arg("n_spatial_points") = 100);
```

**Complete updated section (lines 172-196):**

```cpp:fusion_energy/experiments/heat_flux_on_wall_tungsten/calculations/cpp/bindings.cpp
        .def("get_adaptive_iteration", &ThermalAnalyzer::get_adaptive_iteration,
             "Check if adaptive iteration is enabled")
        .def("analyze_transient", 
             [](ThermalAnalyzer& self, 
                const std::vector<double>& initial_temp,
                py::object heat_flux_func,
                py::object coolant_temp_func,
                double total_time,
                double dt = 0.0,
                int n_spatial_points = 100) -> TransientResult {
                 // Convert Python callables to std::function
                 std::function<double(double)> heat_flux_wrapper = 
                     [heat_flux_func](double t) -> double {
                         return py::cast<double>(heat_flux_func(t));
                     };
                 std::function<double(double)> coolant_temp_wrapper = 
                     [coolant_temp_func](double t) -> double {
                         return py::cast<double>(coolant_temp_func(t));
                     };
                 return self.analyze_transient(initial_temp, heat_flux_wrapper, 
                                               coolant_temp_wrapper, total_time, 
                                               dt, n_spatial_points);
             },
             "Perform transient thermal analysis",
             py::arg("initial_temp"),
             py::arg("heat_flux_func"),
             py::arg("coolant_temp_func"),
             py::arg("total_time"),
             py::arg("dt") = 0.0,
             py::arg("n_spatial_points") = 100)
        .def("analyze_startup", &ThermalAnalyzer::analyze_startup,
             "Perform startup analysis",
             py::arg("initial_temp"),
             py::arg("heat_flux"),
             py::arg("coolant_temp"),
             py::arg("total_time"),
             py::arg("dt") = 0.0,
             py::arg("n_spatial_points") = 100)
        .def("analyze_shutdown", &ThermalAnalyzer::analyze_shutdown,
             "Perform shutdown analysis",
             py::arg("initial_temp"),
             py::arg("coolant_temp"),
             py::arg("total_time"),
             py::arg("dt") = 0.0,
             py::arg("n_spatial_points") = 100);
```

This uses a lambda wrapper that:
1. Accepts Python callables as `py::object`
2. Converts them to `std::function<double(double)>` via lambdas
3. Calls the C++ `analyze_transient` method

After this change, rebuild the module. `analyze_startup` and `analyze_shutdown` should work since they don't require function parameters.

```cpp
        .def("get_adaptive_iteration", &ThermalAnalyzer::get_adaptive_iteration,
             "Check if adaptive iteration is enabled")
        .def("analyze_transient", 
             [](ThermalAnalyzer& self, 
                const std::vector<double>& initial_temp,
                py::object heat_flux_func,
                py::object coolant_temp_func,
                double total_time,
                double dt = 0.0,
                int n_spatial_points = 100) -> TransientResult {
                 // Convert Python callables to std::function
                 std::function<double(double)> heat_flux_wrapper = 
                     [heat_flux_func](double t) -> double {
                         return py::cast<double>(heat_flux_func(t));
                     };
                 std::function<double(double)> coolant_temp_wrapper = 
                     [coolant_temp_func](double t) -> double {
                         return py::cast<double>(coolant_temp_func(t));
                     };
                 return self.analyze_transient(initial_temp, heat_flux_wrapper, 
                                               coolant_temp_wrapper, total_time, 
                                               dt, n_spatial_points);
             },
             "Perform transient thermal analysis",
             py::arg("initial_temp"),
             py::arg("heat_flux_func"),
             py::arg("coolant_temp_func"),
             py::arg("total_time"),
             py::arg("dt") = 0.0,
             py::arg("n_spatial_points") = 100)
        .def("analyze_startup", &ThermalAnalyzer::analyze_startup,
             "Perform startup analysis",
             py::arg("initial_temp"),
             py::arg("heat_flux"),
             py::arg("coolant_temp"),
             py::arg("total_time"),
             py::arg("dt") = 0.0,
             py::arg("n_spatial_points") = 100)
        .def("analyze_shutdown", &ThermalAnalyzer::analyze_shutdown,
             "Perform shutdown analysis",
             py::arg("initial_temp"),
             py::arg("coolant_temp"),
             py::arg("total_time"),
             py::arg("dt") = 0.0,
             py::arg("n_spatial_points") = 100);
```

```cpp
        .def("get_adaptive_iteration", &ThermalAnalyzer::get_adaptive_iteration,
             "Check if adaptive iteration is enabled")
        .def("analyze_transient", 
             [](ThermalAnalyzer& self, 
                const std::vector<double>& initial_temp,
                py::object heat_flux_func,
                py::object coolant_temp_func,
                double total_time,
                double dt = 0.0,
                int n_spatial_points = 100) -> TransientResult {
                 // Convert Python callables to std::function
                 std::function<double(double)> heat_flux_wrapper = 
                     [heat_flux_func](double t) -> double {
                         return py::cast<double>(heat_flux_func(t));
                     };
                 std::function<double(double)> coolant_temp_wrapper = 
                     [coolant_temp_func](double t) -> double {
                         return py::cast<double>(coolant_temp_func(t));
                     };
                 return self.analyze_transient(initial_temp, heat_flux_wrapper, 
                                               coolant_temp_wrapper, total_time, 
                                               dt, n_spatial_points);
             },
             "Perform transient thermal analysis",
             py::arg("initial_temp"),
             py::arg("heat_flux_func"),
             py::arg("coolant_temp_func"),
             py::arg("total_time"),
             py::arg("dt") = 0.0,
             py::arg("n_spatial_points") = 100)
        .def("analyze_startup", &ThermalAnalyzer::analyze_startup,
             "Perform startup analysis",
             py::arg("initial_temp"),
             py::arg("heat_flux"),
             py::arg("coolant_temp"),
             py::arg("total_time"),
             py::arg("dt") = 0.0,
             py::arg("n_spatial_points") = 100)
        .def("analyze_shutdown", &ThermalAnalyzer::analyze_shutdown,
             "Perform shutdown analysis",
             py::arg("initial_temp"),
             py::arg("coolant_temp"),
             py::arg("total_time"),
             py::arg("dt") = 0.0,
             py::arg("n_spatial_points") = 100);
```

---

**User**

@powershell (125-156) 

---

**Cursor**


Checking the current state of `bindings.cpp`:



The bindings look correct. The module likely needs a rebuild. Checking for missing includes in `bindings.cpp`:



Add `#include <functional>` to `bindings.cpp` since the lambda uses `std::function`. Also ensure the module is rebuilt. Here's the fix:

## Fix: Add missing include and rebuild

**1. Add the include at the top of `bindings.cpp`:**

```cpp:fusion_energy/experiments/heat_flux_on_wall_tungsten/calculations/cpp/bindings.cpp
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include <pybind11/numpy.h>
#include <functional>  // ADD THIS LINE for std::function
#include <thermal_analysis.h>
#include <material_properties.h>
```

**2. Rebuild the module:**

After adding the include, rebuild:

```powershell
cd calculations/cpp
Remove-Item -Recurse -Force build -ErrorAction SilentlyContinue
.\build.bat
```

The bindings look correct (lines 202-216 show `analyze_startup` and `analyze_shutdown` are bound). The likely issue is:
1. Missing `#include <functional>` in `bindings.cpp`
2. The module wasn't rebuilt after adding the bindings

After adding the include and rebuilding, `analyze_startup` and `analyze_shutdown` should be available in Python.

**Summary:**
- Add `#include <functional>` at the top of `bindings.cpp` (after line 3)
- Rebuild the C++ module using `.\build.bat`

This should resolve the `AttributeError`.

```cpp
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include <pybind11/numpy.h>
#include <functional>  // ADD THIS LINE for std::function
#include <thermal_analysis.h>
#include <material_properties.h>
```

```powershell
cd calculations/cpp
Remove-Item -Recurse -Force build -ErrorAction SilentlyContinue
.\build.bat
```

---

**User**

@powershell (126-201)Results indicate the startup analysis is not working correctly. would expect the heating rate to be positive and an order of magnitude higher  

---

**Cursor**


Results indicate issues:
1. Negative final temperature (-243.1°C) during startup
2. Negative heating rate (-17.03°C/s)
3. 1,000,001 time steps (hitting the safety limit)

Checking the transient analysis implementation:



Identifying several issues in the transient analysis:



Found several bugs in the transient analysis:

## Issues

1. Line 353: Back surface boundary condition incorrectly adds plasma heat flux. The back surface should only have convection.
2. Lines 396 & 404: Heat flux boundary condition sign is wrong. Heat flux into the wall should increase temperature.
3. Time step may be too small, causing the 1M step limit.

## Fixes for `thermal_analysis.cpp`

**Fix 1: Correct the back surface boundary condition (around line 344-356):**

```cpp:fusion_energy/experiments/heat_flux_on_wall_tungsten/calculations/cpp/thermal_analysis.cpp
    // Boundary condition at back surface (coolant interface)
    // Energy balance: -k * dT/dx = h * (T_back - T_coolant)
    // Heat leaving by conduction = heat removed by convection
    double T_coolant_K = coolant_temp + 273.15;
    
    if (n > 1) {
        double T_interior = T_old[1];
        double k_avg = (material_.thermal_conductivity(T_old[0]) + 
                       material_.thermal_conductivity(T_interior)) / 2.0;
        
        // Energy balance: -k * (T_back - T_interior) / dx = h * (T_back - T_coolant)
        // Rearranging: T_back * (k/dx + h) = k/dx * T_interior + h * T_coolant
        double k_dx = k_avg / dx;
        T_new[0] = (k_dx * T_interior + h_ * T_coolant_K) / (k_dx + h_);
    } else {
        T_new[0] = T_coolant_K;  // If only one point, just use coolant temp
    }
```

**Fix 2: Correct the front surface (plasma-facing) heat flux boundary condition (around line 380-405):**

```cpp:fusion_energy/experiments/heat_flux_on_wall_tungsten/calculations/cpp/thermal_analysis.cpp
    // Boundary condition at front surface (plasma-facing)
    // Heat flux boundary condition: q" = -k * ∂T/∂x
    // For heat flux INTO wall (positive q"), dT/dx is negative (T decreases into wall)
    // So: q" = -k * (T_front - T_prev) / dx
    // Rearranged: T_front = T_prev + (q" * dx) / k
    if (n > 1) {
        int i = n - 1;
        double T_i = T_old[i];
        double T_i_prev = T_old[i-1];
        
        double rho = material_.has_density() ? material_.density(T_i) : material_.get_constant_density();
        double cp = material_.has_specific_heat() ? material_.specific_heat(T_i) : material_.get_constant_specific_heat();
        double k = material_.thermal_conductivity(T_i);
        
        double alpha = k / (rho * cp);
        
        // Heat flux boundary: q" = -k * (T_front - T_prev) / dx
        // For positive q" (into wall), T_front > T_prev
        // T_front = T_prev + (q" * dx) / k
        double T_flux = T_i_prev + (heat_flux * dx) / k;  // FIXED: Changed minus to plus
        
        // Update with diffusion from interior
        double d2T_dx2 = (T_flux - 2.0 * T_i + T_i_prev) / (dx * dx);
        T_new[i] = T_i + alpha * dt * d2T_dx2;
        
        // Enforce heat flux boundary condition
        double k_new = material_.thermal_conductivity(T_new[i]);
        T_new[i] = T_i_prev + (heat_flux * dx) / k_new;  // FIXED: Changed minus to plus
    }
```

**Fix 3: Add minimum time step check to prevent extremely small steps:**

```cpp:fusion_energy/experiments/heat_flux_on_wall_tungsten/calculations/cpp/thermal_analysis.cpp
    // Calculate time step if not provided
    if (dt <= 0.0) {
        dt = calculate_stable_timestep(dx, T_current);
        // Use smaller time step for better accuracy
        dt *= 0.5;
        
        // Ensure minimum time step to prevent excessive iterations
        double min_dt = total_time / 100000.0;  // Max 100k steps
        if (dt < min_dt) {
            dt = min_dt;
        }
    }
```

**Summary of changes:**
1. Line 353: Remove `heat_flux` from back surface boundary (only convection).
2. Line 396: Change `T_flux = T_i_prev - (heat_flux * dx) / k` to `T_flux = T_i_prev + (heat_flux * dx) / k`.
3. Line 404: Change `T_new[i] = T_i_prev - (heat_flux * dx) / k_new` to `T_new[i] = T_i_prev + (heat_flux * dx) / k_new`.
4. Add minimum time step check to prevent excessive iterations.

After these fixes, the startup should show:
- Positive temperature increase
- Positive heating rate
- Reasonable number of time steps

The main issue was the sign error in the heat flux boundary condition: heat flux into the wall should increase temperature, not decrease it.

```cpp
    // Boundary condition at back surface (coolant interface)
    // Energy balance: -k * dT/dx = h * (T_back - T_coolant)
    // Heat leaving by conduction = heat removed by convection
    double T_coolant_K = coolant_temp + 273.15;
    
    if (n > 1) {
        double T_interior = T_old[1];
        double k_avg = (material_.thermal_conductivity(T_old[0]) + 
                       material_.thermal_conductivity(T_interior)) / 2.0;
        
        // Energy balance: -k * (T_back - T_interior) / dx = h * (T_back - T_coolant)
        // Rearranging: T_back * (k/dx + h) = k/dx * T_interior + h * T_coolant
        double k_dx = k_avg / dx;
        T_new[0] = (k_dx * T_interior + h_ * T_coolant_K) / (k_dx + h_);
    } else {
        T_new[0] = T_coolant_K;  // If only one point, just use coolant temp
    }
```

```cpp
    // Boundary condition at front surface (plasma-facing)
    // Heat flux boundary condition: q" = -k * ∂T/∂x
    // For heat flux INTO wall (positive q"), dT/dx is negative (T decreases into wall)
    // So: q" = -k * (T_front - T_prev) / dx
    // Rearranged: T_front = T_prev + (q" * dx) / k
    if (n > 1) {
        int i = n - 1;
        double T_i = T_old[i];
        double T_i_prev = T_old[i-1];
        
        double rho = material_.has_density() ? material_.density(T_i) : material_.get_constant_density();
        double cp = material_.has_specific_heat() ? material_.specific_heat(T_i) : material_.get_constant_specific_heat();
        double k = material_.thermal_conductivity(T_i);
        
        double alpha = k / (rho * cp);
        
        // Heat flux boundary: q" = -k * (T_front - T_prev) / dx
        // For positive q" (into wall), T_front > T_prev
        // T_front = T_prev + (q" * dx) / k
        double T_flux = T_i_prev + (heat_flux * dx) / k;  // FIXED: Changed minus to plus
        
        // Update with diffusion from interior
        double d2T_dx2 = (T_flux - 2.0 * T_i + T_i_prev) / (dx * dx);
        T_new[i] = T_i + alpha * dt * d2T_dx2;
        
        // Enforce heat flux boundary condition
        double k_new = material_.thermal_conductivity(T_new[i]);
        T_new[i] = T_i_prev + (heat_flux * dx) / k_new;  // FIXED: Changed minus to plus
    }
```

```cpp
    // Calculate time step if not provided
    if (dt <= 0.0) {
        dt = calculate_stable_timestep(dx, T_current);
        // Use smaller time step for better accuracy
        dt *= 0.5;
        
        // Ensure minimum time step to prevent excessive iterations
        double min_dt = total_time / 100000.0;  // Max 100k steps
        if (dt < min_dt) {
            dt = min_dt;
        }
    }
```

---

**User**

@powershell (126-170) 

---

**Cursor**


NaN temperatures indicate numerical instability. Checking the current implementation:



The front surface boundary condition is incorrect. The heat flux boundary is applied twice and mixed with diffusion, causing instability. Fix:

## Fix: Correct the front surface boundary condition

The issue is in lines 391-402. The heat flux boundary should be applied directly, not mixed with a diffusion update. Here's the corrected version:

```cpp:fusion_energy/experiments/heat_flux_on_wall_tungsten/calculations/cpp/thermal_analysis.cpp
    // Boundary condition at front surface (plasma-facing)
    // Heat flux boundary condition: q" = -k * ∂T/∂x
    // For heat flux INTO wall (positive q"), dT/dx is negative (T decreases into wall)
    // Using finite difference: q" = -k * (T_front - T_prev) / dx
    // Rearranged: T_front = T_prev + (q" * dx) / k
    if (n > 1) {
        int i = n - 1;
        double T_i = T_old[i];
        double T_i_prev = T_old[i-1];
        
        // First, update interior point with diffusion
        double rho = material_.has_density() ? material_.density(T_i) : material_.get_constant_density();
        double cp = material_.has_specific_heat() ? material_.specific_heat(T_i) : material_.get_constant_specific_heat();
        double k = material_.thermal_conductivity(T_i);
        double alpha = k / (rho * cp);
        
        // Update interior point (i-1) first if needed, then apply boundary
        // For explicit method, update the boundary point using heat flux directly
        // and account for diffusion from interior
        
        // Method: Use ghost point approach or direct application
        // Direct application: T_front = T_prev + (q" * dx) / k
        // But also account for diffusion: T_new[i] = T_old[i] + alpha*dt*d2T/dx2
        // Combine both effects
        
        // Calculate diffusion contribution
        double d2T_dx2 = (T_i_prev - 2.0 * T_i + (i > 1 ? T_old[i-2] : T_i_prev)) / (dx * dx);
        double T_diffusion = T_i + alpha * dt * d2T_dx2;
        
        // Apply heat flux boundary condition
        // q" = -k * (T_front - T_prev) / dx
        // T_front = T_prev + (q" * dx) / k
        double T_prev_new = (i > 1) ? T_new[i-1] : T_i_prev;
        double k_boundary = material_.thermal_conductivity(T_diffusion);
        T_new[i] = T_prev_new + (heat_flux * dx) / k_boundary;
        
        // Stability check: ensure temperature is reasonable
        if (T_new[i] < 0.0 || T_new[i] > 5000.0 || std::isnan(T_new[i])) {
            // Fallback: use simpler approach
            T_new[i] = T_prev_new + (heat_flux * dx) / k;
        }
    }
```

A simpler, more stable approach:

```cpp:fusion_energy/experiments/heat_flux_on_wall_tungsten/calculations/cpp/thermal_analysis.cpp
    // Boundary condition at front surface (plasma-facing)
    // Heat flux boundary condition: q" = -k * ∂T/∂x
    // Using finite difference approximation: q" ≈ -k * (T_front - T_prev) / dx
    // Rearranged: T_front = T_prev + (q" * dx) / k
    if (n > 1) {
        int i = n - 1;
        double T_i_prev = T_old[i-1];
        
        // Get thermal conductivity at the previous point
        double k = material_.thermal_conductivity(T_i_prev);
        
        // Apply heat flux boundary condition directly
        // T_front = T_prev + (q" * dx) / k
        T_new[i] = T_i_prev + (heat_flux * dx) / k;
        
        // Ensure temperature is in valid range
        if (T_new[i] < 0.0 || T_new[i] > 5000.0) {
            // Use material properties at estimated temperature
            double T_est = T_i_prev + (heat_flux * dx) / 170.0;  // Rough estimate
            k = material_.thermal_conductivity(T_est);
            T_new[i] = T_i_prev + (heat_flux * dx) / k;
        }
    }
```

Also add validation to prevent NaN propagation:

```cpp:fusion_energy/experiments/heat_flux_on_wall_tungsten/calculations/cpp/thermal_analysis.cpp
        // Solve one time step
        T_current = solve_timestep_explicit(T_current, heat_flux, coolant_temp, dt, dx);
        
        // Validate results to prevent NaN propagation
        bool has_nan = false;
        for (size_t j = 0; j < T_current.size(); ++j) {
            if (std::isnan(T_current[j]) || std::isinf(T_current[j]) || T_current[j] < 0.0) {
                has_nan = true;
                break;
            }
        }
        
        if (has_nan) {
            // Reset to previous state and use smaller time step
            T_current = T_old_saved;  // Need to save T_old before iteration
            dt *= 0.5;
            continue;
        }
```

Simpler immediate fix: replace lines 375-403 with:

```cpp:fusion_energy/experiments/heat_flux_on_wall_tungsten/calculations/cpp/thermal_analysis.cpp
    // Boundary condition at front surface (plasma-facing)
    // Heat flux boundary: q" = -k * (T_front - T_prev) / dx
    // Rearranged: T_front = T_prev + (q" * dx) / k
    if (n > 1) {
        int i = n - 1;
        double T_i_prev = T_new[i-1];  // Use updated interior temperature
        
        // Get thermal conductivity - use temperature estimate
        double T_estimate = T_i_prev + (heat_flux * dx) / 170.0;  // Rough estimate with k≈170
        double k = material_.thermal_conductivity(T_estimate);
        
        // Apply heat flux boundary condition
        T_new[i] = T_i_prev + (heat_flux * dx) / k;
        
        // Safety check
        if (T_new[i] < 0.0 || T_new[i] > 5000.0 || std::isnan(T_new[i])) {
            k = material_.thermal_conductivity(T_i_prev);
            T_new[i] = T_i_prev + (heat_flux * dx) / k;
        }
    }
```

The key changes:
1. Use `T_new[i-1]` (updated interior) instead of `T_old[i-1]`
2. Apply the boundary condition directly without mixing with diffusion
3. Add safety checks to prevent NaN/inf values

This should resolve the NaN issue and produce stable, physically reasonable results.

```cpp
    // Boundary condition at front surface (plasma-facing)
    // Heat flux boundary condition: q" = -k * ∂T/∂x
    // For heat flux INTO wall (positive q"), dT/dx is negative (T decreases into wall)
    // Using finite difference: q" = -k * (T_front - T_prev) / dx
    // Rearranged: T_front = T_prev + (q" * dx) / k
    if (n > 1) {
        int i = n - 1;
        double T_i = T_old[i];
        double T_i_prev = T_old[i-1];
        
        // First, update interior point with diffusion
        double rho = material_.has_density() ? material_.density(T_i) : material_.get_constant_density();
        double cp = material_.has_specific_heat() ? material_.specific_heat(T_i) : material_.get_constant_specific_heat();
        double k = material_.thermal_conductivity(T_i);
        double alpha = k / (rho * cp);
        
        // Update interior point (i-1) first if needed, then apply boundary
        // For explicit method, update the boundary point using heat flux directly
        // and account for diffusion from interior
        
        // Method: Use ghost point approach or direct application
        // Direct application: T_front = T_prev + (q" * dx) / k
        // But also account for diffusion: T_new[i] = T_old[i] + alpha*dt*d2T/dx2
        // Combine both effects
        
        // Calculate diffusion contribution
        double d2T_dx2 = (T_i_prev - 2.0 * T_i + (i > 1 ? T_old[i-2] : T_i_prev)) / (dx * dx);
        double T_diffusion = T_i + alpha * dt * d2T_dx2;
        
        // Apply heat flux boundary condition
        // q" = -k * (T_front - T_prev) / dx
        // T_front = T_prev + (q" * dx) / k
        double T_prev_new = (i > 1) ? T_new[i-1] : T_i_prev;
        double k_boundary = material_.thermal_conductivity(T_diffusion);
        T_new[i] = T_prev_new + (heat_flux * dx) / k_boundary;
        
        // Stability check: ensure temperature is reasonable
        if (T_new[i] < 0.0 || T_new[i] > 5000.0 || std::isnan(T_new[i])) {
            // Fallback: use simpler approach
            T_new[i] = T_prev_new + (heat_flux * dx) / k;
        }
    }
```

```cpp
    // Boundary condition at front surface (plasma-facing)
    // Heat flux boundary condition: q" = -k * ∂T/∂x
    // Using finite difference approximation: q" ≈ -k * (T_front - T_prev) / dx
    // Rearranged: T_front = T_prev + (q" * dx) / k
    if (n > 1) {
        int i = n - 1;
        double T_i_prev = T_old[i-1];
        
        // Get thermal conductivity at the previous point
        double k = material_.thermal_conductivity(T_i_prev);
        
        // Apply heat flux boundary condition directly
        // T_front = T_prev + (q" * dx) / k
        T_new[i] = T_i_prev + (heat_flux * dx) / k;
        
        // Ensure temperature is in valid range
        if (T_new[i] < 0.0 || T_new[i] > 5000.0) {
            // Use material properties at estimated temperature
            double T_est = T_i_prev + (heat_flux * dx) / 170.0;  // Rough estimate
            k = material_.thermal_conductivity(T_est);
            T_new[i] = T_i_prev + (heat_flux * dx) / k;
        }
    }
```

```cpp
        // Solve one time step
        T_current = solve_timestep_explicit(T_current, heat_flux, coolant_temp, dt, dx);
        
        // Validate results to prevent NaN propagation
        bool has_nan = false;
        for (size_t j = 0; j < T_current.size(); ++j) {
            if (std::isnan(T_current[j]) || std::isinf(T_current[j]) || T_current[j] < 0.0) {
                has_nan = true;
                break;
            }
        }
        
        if (has_nan) {
            // Reset to previous state and use smaller time step
            T_current = T_old_saved;  // Need to save T_old before iteration
            dt *= 0.5;
            continue;
        }
```

```cpp
    // Boundary condition at front surface (plasma-facing)
    // Heat flux boundary: q" = -k * (T_front - T_prev) / dx
    // Rearranged: T_front = T_prev + (q" * dx) / k
    if (n > 1) {
        int i = n - 1;
        double T_i_prev = T_new[i-1];  // Use updated interior temperature
        
        // Get thermal conductivity - use temperature estimate
        double T_estimate = T_i_prev + (heat_flux * dx) / 170.0;  // Rough estimate with k≈170
        double k = material_.thermal_conductivity(T_estimate);
        
        // Apply heat flux boundary condition
        T_new[i] = T_i_prev + (heat_flux * dx) / k;
        
        // Safety check
        if (T_new[i] < 0.0 || T_new[i] > 5000.0 || std::isnan(T_new[i])) {
            k = material_.thermal_conductivity(T_i_prev);
            T_new[i] = T_i_prev + (heat_flux * dx) / k;
        }
    }
```

---

**User**

@powershell (126-201) Results now show a good start up model but cooling is off. lets create a solution that blends the current approach for startup modeling and what was defined previously for cooldown.

---

**Cursor**


Startup looks good, but shutdown is incorrect. During shutdown, `heat_flux = 0`, so the boundary condition `T_new[i] = T_i_prev + (0 * dx) / k = T_i_prev` doesn't allow cooling. Checking the current implementation to propose a fix:



During shutdown, `heat_flux = 0` makes the boundary condition `T_new[i] = T_i_prev`, preventing cooling. Use a blended approach: heat flux boundary when `heat_flux > 0`, and diffusion-based cooling when `heat_flux = 0`.

## Fix: Blended boundary condition for front surface

Replace the front surface boundary condition (lines 375-394) with:

```cpp:fusion_energy/experiments/heat_flux_on_wall_tungsten/calculations/cpp/thermal_analysis.cpp
    // Boundary condition at front surface (plasma-facing)
    // Blended approach: heat flux boundary for startup/operation, diffusion for shutdown
    if (n > 1) {
        int i = n - 1;
        double T_i = T_old[i];
        double T_i_prev = T_old[i-1];
        double T_i_prev2 = (i > 1) ? T_old[i-2] : T_i_prev;
        
        // Get material properties
        double rho = material_.has_density() ? material_.density(T_i) : material_.get_constant_density();
        double cp = material_.has_specific_heat() ? material_.specific_heat(T_i) : material_.get_constant_specific_heat();
        double k = material_.thermal_conductivity(T_i);
        double alpha = k / (rho * cp);
        
        if (heat_flux > 1.0) {
            // STARTUP/OPERATION: Apply heat flux boundary condition
            // q" = -k * (T_front - T_prev) / dx
            // T_front = T_prev + (q" * dx) / k
            double T_i_prev_new = T_new[i-1];  // Use updated interior temperature
            double T_estimate = T_i_prev_new + (heat_flux * dx) / 170.0;  // Rough estimate
            k = material_.thermal_conductivity(T_estimate);
            T_new[i] = T_i_prev_new + (heat_flux * dx) / k;
        } else {
            // SHUTDOWN: Use diffusion-based cooling (zero heat flux = insulated or natural cooling)
            // Update using diffusion from interior, similar to interior points
            // Use second-order finite difference with ghost point approach
            // For zero heat flux: dT/dx = 0 at boundary, so T_front ≈ T_prev
            // But also account for diffusion: T_new[i] = T_old[i] + alpha*dt*d2T/dx2
            
            // Method 1: Diffusion update (allows natural cooling)
            double d2T_dx2 = (T_i_prev - 2.0 * T_i + T_i_prev) / (dx * dx);
            T_new[i] = T_i + alpha * dt * d2T_dx2;
            
            // Method 2: Zero gradient boundary (T_front = T_prev) with diffusion
            // This allows the surface to cool as interior cools
            double T_prev_new = T_new[i-1];
            double T_diffusion = T_i + alpha * dt * d2T_dx2;
            
            // Blend: mostly follow interior cooling, but maintain smooth gradient
            T_new[i] = 0.7 * T_diffusion + 0.3 * T_prev_new;
        }
        
        // Safety check
        if (T_new[i] < 0.0 || T_new[i] > 5000.0 || std::isnan(T_new[i])) {
            // Fallback
            if (heat_flux > 1.0) {
                k = material_.thermal_conductivity(T_i_prev);
                T_new[i] = T_i_prev + (heat_flux * dx) / k;
            } else {
                T_new[i] = T_new[i-1];  // Follow interior
            }
        }
    }
```

Simpler version focusing on the shutdown case:

```cpp:fusion_energy/experiments/heat_flux_on_wall_tungsten/calculations/cpp/thermal_analysis.cpp
    // Boundary condition at front surface (plasma-facing)
    // Blended approach: heat flux boundary for startup/operation, diffusion for shutdown
    if (n > 1) {
        int i = n - 1;
        double T_i = T_old[i];
        double T_i_prev = T_old[i-1];
        
        if (heat_flux > 1.0) {
            // STARTUP/OPERATION: Apply heat flux boundary condition
            // q" = -k * (T_front - T_prev) / dx
            // T_front = T_prev + (q" * dx) / k
            double T_i_prev_new = T_new[i-1];  // Use updated interior temperature
            double T_estimate = T_i_prev_new + (heat_flux * dx) / 170.0;  // Rough estimate
            double k = material_.thermal_conductivity(T_estimate);
            T_new[i] = T_i_prev_new + (heat_flux * dx) / k;
        } else {
            // SHUTDOWN: Zero heat flux - use diffusion-based cooling
            // Update using diffusion equation, allowing natural cooling
            double rho = material_.has_density() ? material_.density(T_i) : material_.get_constant_density();
            double cp = material_.has_specific_heat() ? material_.specific_heat(T_i) : material_.get_constant_specific_heat();
            double k = material_.thermal_conductivity(T_i);
            double alpha = k / (rho * cp);
            
            // Use diffusion update: T_new = T_old + alpha*dt*d2T/dx2
            // For boundary with zero gradient, use: d2T/dx2 ≈ (T_prev - T_i) / dx²
            // This allows the surface to cool as heat diffuses away
            double T_prev_new = T_new[i-1];
            double d2T_dx2 = (T_prev_new - 2.0 * T_i + T_i_prev) / (dx * dx);
            T_new[i] = T_i + alpha * dt * d2T_dx2;
            
            // Ensure it doesn't exceed interior temperature (zero heat flux means no external heating)
            if (T_new[i] > T_prev_new) {
                T_new[i] = T_prev_new;  // Zero gradient boundary
            }
        }
        
        // Safety check
        if (T_new[i] < 0.0 || T_new[i] > 5000.0 || std::isnan(T_new[i])) {
            // Fallback to simple approach
            if (heat_flux > 1.0) {
                double k = material_.thermal_conductivity(T_i_prev);
                T_new[i] = T_i_prev + (heat_flux * dx) / k;
            } else {
                T_new[i] = T_new[i-1];  // Follow interior for shutdown
            }
        }
    }
```

This approach:
1. Startup/Operation (`heat_flux > 0`): Uses the heat flux boundary condition (current working approach).
2. Shutdown (`heat_flux = 0`): Uses diffusion-based cooling, allowing the surface to cool naturally as heat flows to the interior and then to the coolant.

The key change: during shutdown, the front surface cools via diffusion rather than being fixed to the interior temperature, which enables proper cooling behavior.

```cpp
    // Boundary condition at front surface (plasma-facing)
    // Blended approach: heat flux boundary for startup/operation, diffusion for shutdown
    if (n > 1) {
        int i = n - 1;
        double T_i = T_old[i];
        double T_i_prev = T_old[i-1];
        double T_i_prev2 = (i > 1) ? T_old[i-2] : T_i_prev;
        
        // Get material properties
        double rho = material_.has_density() ? material_.density(T_i) : material_.get_constant_density();
        double cp = material_.has_specific_heat() ? material_.specific_heat(T_i) : material_.get_constant_specific_heat();
        double k = material_.thermal_conductivity(T_i);
        double alpha = k / (rho * cp);
        
        if (heat_flux > 1.0) {
            // STARTUP/OPERATION: Apply heat flux boundary condition
            // q" = -k * (T_front - T_prev) / dx
            // T_front = T_prev + (q" * dx) / k
            double T_i_prev_new = T_new[i-1];  // Use updated interior temperature
            double T_estimate = T_i_prev_new + (heat_flux * dx) / 170.0;  // Rough estimate
            k = material_.thermal_conductivity(T_estimate);
            T_new[i] = T_i_prev_new + (heat_flux * dx) / k;
        } else {
            // SHUTDOWN: Use diffusion-based cooling (zero heat flux = insulated or natural cooling)
            // Update using diffusion from interior, similar to interior points
            // Use second-order finite difference with ghost point approach
            // For zero heat flux: dT/dx = 0 at boundary, so T_front ≈ T_prev
            // But also account for diffusion: T_new[i] = T_old[i] + alpha*dt*d2T/dx2
            
            // Method 1: Diffusion update (allows natural cooling)
            double d2T_dx2 = (T_i_prev - 2.0 * T_i + T_i_prev) / (dx * dx);
            T_new[i] = T_i + alpha * dt * d2T_dx2;
            
            // Method 2: Zero gradient boundary (T_front = T_prev) with diffusion
            // This allows the surface to cool as interior cools
            double T_prev_new = T_new[i-1];
            double T_diffusion = T_i + alpha * dt * d2T_dx2;
            
            // Blend: mostly follow interior cooling, but maintain smooth gradient
            T_new[i] = 0.7 * T_diffusion + 0.3 * T_prev_new;
        }
        
        // Safety check
        if (T_new[i] < 0.0 || T_new[i] > 5000.0 || std::isnan(T_new[i])) {
            // Fallback
            if (heat_flux > 1.0) {
                k = material_.thermal_conductivity(T_i_prev);
                T_new[i] = T_i_prev + (heat_flux * dx) / k;
            } else {
                T_new[i] = T_new[i-1];  // Follow interior
            }
        }
    }
```

```cpp
    // Boundary condition at front surface (plasma-facing)
    // Blended approach: heat flux boundary for startup/operation, diffusion for shutdown
    if (n > 1) {
        int i = n - 1;
        double T_i = T_old[i];
        double T_i_prev = T_old[i-1];
        
        if (heat_flux > 1.0) {
            // STARTUP/OPERATION: Apply heat flux boundary condition
            // q" = -k * (T_front - T_prev) / dx
            // T_front = T_prev + (q" * dx) / k
            double T_i_prev_new = T_new[i-1];  // Use updated interior temperature
            double T_estimate = T_i_prev_new + (heat_flux * dx) / 170.0;  // Rough estimate
            double k = material_.thermal_conductivity(T_estimate);
            T_new[i] = T_i_prev_new + (heat_flux * dx) / k;
        } else {
            // SHUTDOWN: Zero heat flux - use diffusion-based cooling
            // Update using diffusion equation, allowing natural cooling
            double rho = material_.has_density() ? material_.density(T_i) : material_.get_constant_density();
            double cp = material_.has_specific_heat() ? material_.specific_heat(T_i) : material_.get_constant_specific_heat();
            double k = material_.thermal_conductivity(T_i);
            double alpha = k / (rho * cp);
            
            // Use diffusion update: T_new = T_old + alpha*dt*d2T/dx2
            // For boundary with zero gradient, use: d2T/dx2 ≈ (T_prev - T_i) / dx²
            // This allows the surface to cool as heat diffuses away
            double T_prev_new = T_new[i-1];
            double d2T_dx2 = (T_prev_new - 2.0 * T_i + T_i_prev) / (dx * dx);
            T_new[i] = T_i + alpha * dt * d2T_dx2;
            
            // Ensure it doesn't exceed interior temperature (zero heat flux means no external heating)
            if (T_new[i] > T_prev_new) {
                T_new[i] = T_prev_new;  // Zero gradient boundary
            }
        }
        
        // Safety check
        if (T_new[i] < 0.0 || T_new[i] > 5000.0 || std::isnan(T_new[i])) {
            // Fallback to simple approach
            if (heat_flux > 1.0) {
                double k = material_.thermal_conductivity(T_i_prev);
                T_new[i] = T_i_prev + (heat_flux * dx) / k;
            } else {
                T_new[i] = T_new[i-1];  // Follow interior for shutdown
            }
        }
    }
```

---

**User**

@powershell (126-201) 

---

**Cursor**


Shutdown still shows temperature increasing. Checking the current implementation:



The shutdown boundary condition is unstable. For zero heat flux, we need a zero gradient (T_front = T_prev) that still allows cooling. Here's a corrected version:

## Fix: Improved shutdown boundary condition

Replace the shutdown section (lines 390-409) with a more stable approach:

```cpp:fusion_energy/experiments/heat_flux_on_wall_tungsten/calculations/cpp/thermal_analysis.cpp
        } else {
            // SHUTDOWN: Zero heat flux - insulated boundary condition
            // Zero heat flux means: q" = -k * dT/dx = 0, so dT/dx = 0
            // This means T_front = T_prev (zero gradient)
            // The surface cools as the interior cools via diffusion
            
            // Simple approach: enforce zero gradient boundary
            // T_front follows the interior point, allowing natural cooling
            T_new[i] = T_new[i-1];
            
            // Alternative: Use diffusion with zero gradient constraint
            // This allows the surface to cool slightly faster than interior
            // but maintains stability
            double rho = material_.has_density() ? material_.density(T_i) : material_.get_constant_density();
            double cp = material_.has_specific_heat() ? material_.specific_heat(T_i) : material_.get_constant_specific_heat();
            double k = material_.thermal_conductivity(T_i);
            double alpha = k / (rho * cp);
            
            // Use ghost point method for zero gradient boundary
            // For dT/dx = 0 at boundary: T[i+1] = T[i-1] (ghost point)
            // Then: d2T/dx2 = (T[i+1] - 2*T[i] + T[i-1]) / dx² = 2*(T[i-1] - T[i]) / dx²
            double T_prev_new = T_new[i-1];
            double d2T_dx2 = 2.0 * (T_prev_new - T_i) / (dx * dx);
            double T_diffusion = T_i + alpha * dt * d2T_dx2;
            
            // Blend: mostly follow interior (zero gradient), but allow slight diffusion
            T_new[i] = 0.9 * T_prev_new + 0.1 * T_diffusion;
            
            // Ensure it doesn't exceed interior (zero heat flux = no external heating)
            if (T_new[i] > T_prev_new) {
                T_new[i] = T_prev_new;
            }
        }
```

Even simpler and more stable:

```cpp:fusion_energy/experiments/heat_flux_on_wall_tungsten/calculations/cpp/thermal_analysis.cpp
        } else {
            // SHUTDOWN: Zero heat flux boundary condition
            // Zero heat flux: q" = -k * dT/dx = 0 → dT/dx = 0
            // This means T_front = T_prev (zero gradient)
            // Surface temperature follows interior, allowing natural cooling
            
            // Simply enforce zero gradient: T_front = T_prev
            // The interior cooling (via diffusion to coolant) will naturally cool the surface
            T_new[i] = T_new[i-1];
        }
```

This enforces zero gradient (T_front = T_prev) during shutdown, so the surface follows the interior as it cools. The interior cools via diffusion to the coolant at the back surface.

If you want a small diffusion correction, use this version:

```cpp:fusion_energy/experiments/heat_flux_on_wall_tungsten/calculations/cpp/thermal_analysis.cpp
        } else {
            // SHUTDOWN: Zero heat flux - insulated boundary
            // Zero gradient: T_front = T_prev
            // Allow slight diffusion correction for numerical stability
            double T_prev_new = T_new[i-1];
            double T_i = T_old[i];
            
            // Get material properties
            double rho = material_.has_density() ? material_.density(T_i) : material_.get_constant_density();
            double cp = material_.has_specific_heat() ? material_.specific_heat(T_i) : material_.get_constant_specific_heat();
            double k = material_.thermal_conductivity(T_i);
            double alpha = k / (rho * cp);
            
            // Zero gradient boundary with ghost point method
            // For dT/dx = 0: T[i+1] = T[i-1], so d2T/dx2 = 2*(T[i-1] - T[i])/dx²
            double d2T_dx2 = 2.0 * (T_prev_new - T_i) / (dx * dx);
            double T_diffusion = T_i + alpha * dt * d2T_dx2;
            
            // Enforce zero gradient but allow slight diffusion correction
            T_new[i] = T_prev_new;
            
            // Small correction to maintain numerical stability
            if (T_diffusion < T_prev_new) {
                T_new[i] = 0.95 * T_prev_new + 0.05 * T_diffusion;
            }
        }
```

The simplest fix is to set `T_new[i] = T_new[i-1]` during shutdown, which enforces zero gradient and lets the surface cool with the interior. This should resolve the temperature increase during shutdown.

```cpp
        } else {
            // SHUTDOWN: Zero heat flux - insulated boundary condition
            // Zero heat flux means: q" = -k * dT/dx = 0, so dT/dx = 0
            // This means T_front = T_prev (zero gradient)
            // The surface cools as the interior cools via diffusion
            
            // Simple approach: enforce zero gradient boundary
            // T_front follows the interior point, allowing natural cooling
            T_new[i] = T_new[i-1];
            
            // Alternative: Use diffusion with zero gradient constraint
            // This allows the surface to cool slightly faster than interior
            // but maintains stability
            double rho = material_.has_density() ? material_.density(T_i) : material_.get_constant_density();
            double cp = material_.has_specific_heat() ? material_.specific_heat(T_i) : material_.get_constant_specific_heat();
            double k = material_.thermal_conductivity(T_i);
            double alpha = k / (rho * cp);
            
            // Use ghost point method for zero gradient boundary
            // For dT/dx = 0 at boundary: T[i+1] = T[i-1] (ghost point)
            // Then: d2T/dx2 = (T[i+1] - 2*T[i] + T[i-1]) / dx² = 2*(T[i-1] - T[i]) / dx²
            double T_prev_new = T_new[i-1];
            double d2T_dx2 = 2.0 * (T_prev_new - T_i) / (dx * dx);
            double T_diffusion = T_i + alpha * dt * d2T_dx2;
            
            // Blend: mostly follow interior (zero gradient), but allow slight diffusion
            T_new[i] = 0.9 * T_prev_new + 0.1 * T_diffusion;
            
            // Ensure it doesn't exceed interior (zero heat flux = no external heating)
            if (T_new[i] > T_prev_new) {
                T_new[i] = T_prev_new;
            }
        }
```

```cpp
        } else {
            // SHUTDOWN: Zero heat flux boundary condition
            // Zero heat flux: q" = -k * dT/dx = 0 → dT/dx = 0
            // This means T_front = T_prev (zero gradient)
            // Surface temperature follows interior, allowing natural cooling
            
            // Simply enforce zero gradient: T_front = T_prev
            // The interior cooling (via diffusion to coolant) will naturally cool the surface
            T_new[i] = T_new[i-1];
        }
```

```cpp
        } else {
            // SHUTDOWN: Zero heat flux - insulated boundary
            // Zero gradient: T_front = T_prev
            // Allow slight diffusion correction for numerical stability
            double T_prev_new = T_new[i-1];
            double T_i = T_old[i];
            
            // Get material properties
            double rho = material_.has_density() ? material_.density(T_i) : material_.get_constant_density();
            double cp = material_.has_specific_heat() ? material_.specific_heat(T_i) : material_.get_constant_specific_heat();
            double k = material_.thermal_conductivity(T_i);
            double alpha = k / (rho * cp);
            
            // Zero gradient boundary with ghost point method
            // For dT/dx = 0: T[i+1] = T[i-1], so d2T/dx2 = 2*(T[i-1] - T[i])/dx²
            double d2T_dx2 = 2.0 * (T_prev_new - T_i) / (dx * dx);
            double T_diffusion = T_i + alpha * dt * d2T_dx2;
            
            // Enforce zero gradient but allow slight diffusion correction
            T_new[i] = T_prev_new;
            
            // Small correction to maintain numerical stability
            if (T_diffusion < T_prev_new) {
                T_new[i] = 0.95 * T_prev_new + 0.05 * T_diffusion;
            }
        }
```

---

**User**

@powershell (141-214) 

---

**Cursor**

Two root causes:
- The time-step logic increases dt above the stability limit, causing blow-ups in shutdown.
- The front-surface (plasma) boundary during shutdown should enforce zero gradient strictly.

Apply these small, targeted edits.

1) Do not increase dt beyond stability
Replace the dt block so we never raise dt. Accept more steps rather than instability.

```442:449:fusion_energy/experiments/heat_flux_on_wall_tungsten/calculations/cpp/thermal_analysis.cpp
    // Calculate time step if not provided
    if (dt <= 0.0) {
        dt = calculate_stable_timestep(dx, T_current);
        // Use smaller time step for better accuracy and stability
        dt *= 0.5;

        // IMPORTANT: Do NOT increase dt beyond stability; accept more steps if needed
        // (Removed previous logic that raised dt to enforce a step cap)
    }
```

2) Enforce zero-gradient (insulated) front boundary for shutdown
Use strict zero-flux when heat_flux ≈ 0: T_front = T_prev (follows interior). This lets the surface cool naturally via diffusion to the coolant at the back.

```382:419:fusion_energy/experiments/heat_flux_on_wall_tungsten/calculations/cpp/thermal_analysis.cpp
        if (heat_flux > 1.0) {
            // STARTUP/OPERATION: Apply heat flux boundary condition
            // q" = -k * (T_front - T_prev) / dx  →  T_front = T_prev + (q" * dx) / k
            double T_i_prev_new = T_new[i-1];  // Use updated interior temperature
            double T_estimate = T_i_prev_new + (heat_flux * dx) / 170.0;  // Rough estimate for k
            double k = material_.thermal_conductivity(T_estimate);
            T_new[i] = T_i_prev_new + (heat_flux * dx) / k;
        } else {
            // SHUTDOWN: Zero heat flux (insulated) → dT/dx = 0 at front
            // Enforce zero-gradient strictly: T_front follows interior
            T_new[i] = T_new[i-1];
        }

        // Safety check
        if (T_new[i] < 0.0 || T_new[i] > 5000.0 || std::isnan(T_new[i])) {
            if (heat_flux > 1.0) {
                double k = material_.thermal_conductivity(T_i_prev);
                T_new[i] = T_i_prev + (heat_flux * dx) / k;
            } else {
                T_new[i] = T_new[i-1];  // Follow interior for shutdown
            }
        }
```

3) Optional: lightweight adaptive safeguard
If any NaN/inf appears, halve dt and retry the same step (prevents runaway without complicating flow).

```450:479:fusion_energy/experiments/heat_flux_on_wall_tungsten/calculations/cpp/thermal_analysis.cpp
    while (t < total_time) {
        // Get current boundary conditions
        double heat_flux = heat_flux_func(t);
        double coolant_temp = coolant_temp_func(t);

        // Save current state for retry on instability
        std::vector<double> T_before = T_current;

        // Solve one time step
        T_current = solve_timestep_explicit(T_current, heat_flux, coolant_temp, dt, dx);

        // Validate and adapt dt if needed
        bool bad = false;
        for (double Tk : T_current) {
            if (std::isnan(Tk) || std::isinf(Tk) || Tk < 0.0) { bad = true; break; }
        }
        if (bad) {
            // Retry with smaller time step
            T_current = T_before;
            dt *= 0.5;
            continue;  // retry same time t
        }
        ...
```

Why this fixes shutdown:
- With no heat source (q"=0), the front stays zero-gradient (no artificial heating), while the back convects to the coolant, so the whole slab cools down monotonically.
- Removing the dt “minimum” clamp prevents dt from being raised above the CFL stability limit, avoiding numerical explosions.

Run your test again after rebuilding. You should see:
- Startup: positive heating at the front surface to ~2.4–2.5 k°C (as before).
- Shutdown: temperatures decrease toward coolant, no spikes; heating/cooling rates with the correct sign.

- Changes made:
  - Prevented unstable dt inflation.
  - Simplified and stabilized shutdown boundary to zero-gradient.
  - Added optional adaptive retry on instability.

```cpp
    // Calculate time step if not provided
    if (dt <= 0.0) {
        dt = calculate_stable_timestep(dx, T_current);
        // Use smaller time step for better accuracy and stability
        dt *= 0.5;

        // IMPORTANT: Do NOT increase dt beyond stability; accept more steps if needed
        // (Removed previous logic that raised dt to enforce a step cap)
    }
```

```cpp
        if (heat_flux > 1.0) {
            // STARTUP/OPERATION: Apply heat flux boundary condition
            // q" = -k * (T_front - T_prev) / dx  →  T_front = T_prev + (q" * dx) / k
            double T_i_prev_new = T_new[i-1];  // Use updated interior temperature
            double T_estimate = T_i_prev_new + (heat_flux * dx) / 170.0;  // Rough estimate for k
            double k = material_.thermal_conductivity(T_estimate);
            T_new[i] = T_i_prev_new + (heat_flux * dx) / k;
        } else {
            // SHUTDOWN: Zero heat flux (insulated) → dT/dx = 0 at front
            // Enforce zero-gradient strictly: T_front follows interior
            T_new[i] = T_new[i-1];
        }

        // Safety check
        if (T_new[i] < 0.0 || T_new[i] > 5000.0 || std::isnan(T_new[i])) {
            if (heat_flux > 1.0) {
                double k = material_.thermal_conductivity(T_i_prev);
                T_new[i] = T_i_prev + (heat_flux * dx) / k;
            } else {
                T_new[i] = T_new[i-1];  // Follow interior for shutdown
            }
        }
```

```cpp
    while (t < total_time) {
        // Get current boundary conditions
        double heat_flux = heat_flux_func(t);
        double coolant_temp = coolant_temp_func(t);

        // Save current state for retry on instability
        std::vector<double> T_before = T_current;

        // Solve one time step
        T_current = solve_timestep_explicit(T_current, heat_flux, coolant_temp, dt, dx);

        // Validate and adapt dt if needed
        bool bad = false;
        for (double Tk : T_current) {
            if (std::isnan(Tk) || std::isinf(Tk) || Tk < 0.0) { bad = true; break; }
        }
        if (bad) {
            // Retry with smaller time step
            T_current = T_before;
            dt *= 0.5;
            continue;  // retry same time t
        }
        ...
```

---

**User**

Things are working now ammend the @README.md with our findings 

---

**Cursor**


Updating the README with transient thermal analysis findings and documentation.



Updating the README with transient thermal analysis documentation:


```markdown
# Fusion Reactor First Wall Heat Flux and Material Selection

## Overview

This repository contains calculations and analysis for determining the maximum temperature in a tungsten first wall of a deuterium-tritium (D-T) fusion reactor under extreme heat flux conditions. The problem addresses one of the most critical engineering challenges in fusion energy: managing the extreme thermal and radiation environment at the plasma-facing components (PFCs).

This project uses a **C++ backend / Python frontend architecture** for high-performance thermal calculations with modern visualization and data analytics capabilities.

**✨ New Feature: Temperature-Dependent Material Properties**  
The analysis now supports temperature-dependent material properties, including thermal conductivity, specific heat capacity, and density. This enables more accurate thermal analysis by accounting for how material properties change with temperature, which is critical for fusion reactor applications where temperature gradients can be extreme.

## Problem Description

### Scenario
A D-T fusion reactor operates at steady state with plasma generating significant heat flux onto the inner surface of the first wall. The first wall is constructed from tungsten tiles, which must withstand:
- High temperatures
- Intense neutron bombardment
- Localized peak heat flux of **10 MW/m²**
- Wall thickness: **1 cm** (0.01 m)

A coolant (e.g., pressurized helium) flows behind the first wall to extract heat.

### Objective
1. Determine the maximum temperature within the tungsten first wall
2. Assess if the temperature exceeds material limits
3. Consider long-term neutron-induced material degradation
4. Address remote maintenance requirements

## Key Engineering Challenges

### 1. Extreme Heat Flux
Plasma-facing components must handle heat loads significantly higher than conventional power plants, requiring:
- Advanced cooling systems
- Materials with high thermal conductivity
- Optimized heat transfer surfaces

### 2. Neutron Damage (Radiation Embrittlement)
High-energy neutrons cause:
- Atomic displacements
- Material embrittlement
- Swelling over time
- Reduced structural integrity and lifetime

### 3. Material Selection and Lifetime
Engineers must select materials (tungsten or low-activation alloys) that can survive these conditions for reasonable periods (months to years) to maintain economic viability.

### 4. Remote Handling
Due to radioactivity after neutron bombardment, all maintenance, inspection, and replacement must be performed by specialized robots, adding design complexity.

## Simplified Thermal Analysis

### Given Parameters

| Parameter | Symbol | Value | Units |
|-----------|--------|-------|-------|
| Peak heat flux | q" | 10 | MW/m² |
| Wall thickness | Δx | 1 | cm (0.01 m) |
| Thermal conductivity (tungsten) | k | 170 | W/m·K (constant) or k(T) (temperature-dependent) |
| Heat transfer coefficient | h | 7,000 | W/m²·K |
| Coolant temperature | T_coolant | (assumed) | °C or K |

### Temperature Calculations

#### Step 1: Temperature Drop Across the Wall

Using Fourier's law of heat conduction:

```
ΔT = (q" × Thickness) / k
```

Where:
- ΔT = temperature drop across the wall
- q" = heat flux (10 MW/m² = 10 × 10⁶ W/m²)
- Thickness = wall thickness (0.01 m)
- k = thermal conductivity (170 W/m·K)

#### Step 2: Back Surface Temperature (Coolant Interface)

Using Newton's Law of Cooling:

```
q" = h(T_wall_back - T_coolant)
```

Rearranging to solve for T_wall_back:

```
T_wall_back = T_coolant + (q" / h)
```

Where:
- h = heat transfer coefficient (7,000 W/m²·K)
- T_wall_back = temperature at the coolant-facing surface
- T_coolant = coolant temperature

#### Step 3: Maximum Temperature (Plasma-Facing Surface)

```
T_max = T_wall_back + ΔT
```

Or combining the equations:

```
T_max = T_coolant + (q" / h) + (q" × Thickness) / k
```

**Note:** The original analysis used constant material properties. The current implementation supports both constant and temperature-dependent properties for improved accuracy. When using temperature-dependent properties, the analysis employs an iterative solver to account for the non-linear relationship between temperature and material properties.

## Temperature-Dependent Material Properties

### Overview

Material properties in fusion reactors vary significantly with temperature. For example, tungsten's thermal conductivity decreases from ~170 W/m·K at 300°C to ~100 W/m·K at 2000°C. This temperature dependence significantly affects thermal analysis results, typically leading to 5-15% higher maximum temperatures compared to constant property analysis.

### Supported Properties

The implementation supports temperature-dependent:

1. **Thermal Conductivity** `k(T)` - Critical for heat conduction calculations
2. **Specific Heat Capacity** `cp(T)` - Important for transient analysis and thermal mass
3. **Density** `ρ(T)` - Accounts for thermal expansion effects
4. **Thermal Diffusivity** `α(T) = k(T) / [ρ(T) · cp(T)]` - Derived property for heat transfer analysis

### Property Representation

Material properties are represented as polynomial functions:
```
P(T) = a₀ + a₁T + a₂T² + a₃T³ + ...
```
where `T` is temperature in Kelvin.

### Material Library System

Materials can be loaded from JSON files with the following structure:

```json
{
    "material_name": {
        "name": "tungsten",
        "thermal_conductivity": {
            "type": "polynomial",
            "coefficients": [173.0, -0.032, 1.2e-5, -2.0e-9],
            "temperature_range": {
                "min": 300.0,
                "max": 2500.0,
                "unit": "Kelvin"
            }
        },
        "specific_heat": {
            "type": "polynomial",
            "coefficients": [120.0, 0.02, -5.0e-6, 1.0e-9]
        },
        "density": {
            "type": "polynomial",
            "coefficients": [19300.0, -0.5, 1.0e-4]
        }
    }
}
```

### Iterative Solver

For temperature-dependent properties, the analysis uses an iterative solver that:
- Starts with an initial temperature profile estimate
- Updates material properties based on local temperature
- Iterates until convergence (typically 5-10 iterations)
- Provides convergence diagnostics and history

**Convergence Criteria:**
- Relative error tolerance: 1e-4 (default)
- Maximum iterations: 20 (default)
- Adaptive iteration near plasma surface for improved accuracy

**Solver Features:**
- Enhanced convergence checking (absolute and relative error)
- Adaptive iteration in high-gradient regions
- Convergence history tracking
- Configurable solver parameters

## The Deeper Engineering Problem

This simplified calculation provides a first-order estimate, but the true challenge is far more complex:

### Real-World Complications
- **Thermal cycling**: Repeated heating and cooling during reactor operation
- **Radiation effects**: Neutron-induced changes to material properties
- **Complex geometry**: 3D heat transfer in non-uniform tile configurations
- **Hydrogen embrittlement**: Tritium and deuterium absorption
- **Massive forces**: Electromagnetic and mechanical stresses
- **Corrosive coolants**: Chemical compatibility issues

### Required Approach
Engineers must rely on:
- Multi-physics simulations combining thermal, structural, and radiation effects
- Data from smaller-scale experiments
- Conservative design margins
- Robust remote handling systems for frequent replacements

### Testing Limitations
No existing facility can fully replicate the combined, unprecedented conditions of a commercial fusion reactor, making this one of the greatest materials engineering challenges of our time.

## Repository Contents

```
.
├── README.md                       # This file
├── calculations/
│ ├── cpp/                          # C++ backend source code
│ │ ├── thermal_analysis.h          # Header file
│ │ ├── thermal_analysis.cpp        # Implementation
│ │ ├── material_properties.h       # Material properties class (Phase 1-4)
│ │ ├── material_properties.cpp     # Material properties implementation
│ │ ├── bindings.cpp                # Python bindings (pybind11)
│ │ ├── CMakeLists.txt              # CMake build configuration
│ │ ├── build.bat                   # Windows build script
│ │ └── build/                      # Build directory (generated, gitignored)
│ ├── python/                       # Python frontend
│ │ ├── thermal_analysis.py         # Python wrapper interface
│ │ ├── material_library.py         # Material library for loading from files (Phase 3)
│ │ ├── thermal_analysis_py.pyd     # Compiled C++ module (built)
│ │ ├── python312.dll               # Python DLL (copied during build)
│ │ ├── __init__.py
│ │ └── test/                       # Test scripts
│ │   ├── test_temperature_dependent.py      # Phase 1 test
│ │   ├── test_phase2_diagnostics.py          # Phase 2 test
│ │   ├── test_phase3_material_loading.py     # Phase 3 test
│ │   ├── test_phase4_extended_properties.py  # Phase 4 test
│ │   └── test_comprehensive_temperature_dependency.py  # Comprehensive test
│ └── results/                      # Output data and plots
├── data/
│ ├── input/                        # Input data files
│ │ └── materials/                  # Material property JSON files
│ │   ├── tungsten_properties.json  # Tungsten with extended properties
│ │   ├── steel_properties.json     # Steel materials
│ │   └── sic_composite_properties.json  # SiC composite
│ └── output/                       # Generated data files
├── docs/
│ ├── problem_statement.md          # Detailed problem description
│ ├── theory.md                     # Heat transfer theory and equations
│ └── references.bib                # Academic references
├── visualization/
│ ├── plot_temperature.py           # Plot temperature profiles
│ ├── data_analytics.py             # Data analysis and post-processing
│ └── test_visualization.py         # Visualization tests
└── requirements.txt                # Python dependencies
```


## System Requirements

- **Operating System:** Windows 10/11 (64-bit)
- **Python:** 3.12.x (required - module is built for Python 3.12)
- **Compiler:** MSVC 2019 or later (comes with Visual Studio)
- **Build Tools:** CMake 3.15+
- **Memory:** 4GB RAM minimum
- **Disk Space:** ~500MB for build artifacts

**Note for Linux/macOS users:** The current build system is Windows-specific. For Linux/macOS, you'll need to:
- Modify `build.bat` to a shell script
- Adjust CMake paths for Unix systems
- Ensure Python 3.12 development headers are installed

## Prerequisites

### Required Software

**Python 3.12** (required - module is built for Python 3.12)
python --version  # Must be 3.12.x**CMake 3.15 or later**
- Download from: https://cmake.org/download/
- Or install via: `winget install Kitware.CMake`

**Visual Studio 2019 or later** (with C++ build tools)
- Includes MSVC compiler
- Visual C++ Redistributables (usually installed with Visual Studio)

**Visual C++ Redistributables** (if not installed with Visual Studio)hell
winget install Microsoft.VCRedist.2015+.x64
# Or download from: https://aka.ms/vs/17/release/vc_redist.x64.exe### 

Python Packages
```
pip install -r requirements.txt
# or
pip install numpy matplotlib pandas scipy pybind11
```
**Verify Python Version:**
```
python --version  # Must be 3.12.x
```
**Note:** The C++ module (`thermal_analysis_py.pyd`) is compiled for Python 3.12. If you're using a different Python version, you'll need to rebuild the module (see Building section).

## Usage

### Quick Start

1. **Install Dependencies:**
   ```
   pip install -r requirements.txt

   ```
   2. **Build C++ Module (if not already built):**
   ```
   cd calculations/cpp
   .\build.bat
   ```
   3. **Run Analysis (Constant Properties):**
   ```python
   from calculations.python.thermal_analysis import ThermalAnalysis
   
   analyzer = ThermalAnalysis()
   result = analyzer.run_analysis(10e6, 300)  # 10 MW/m², 300°C
   print(f"Max temperature: {result.max_temperature:.2f}°C")
   ```

   4. **Run Analysis (Temperature-Dependent Properties):**
   ```python
   from calculations.python.thermal_analysis import ThermalAnalysis, MaterialLibrary
   
   # Load material from file
   library = MaterialLibrary()
   tungsten = library.load_from_json('tungsten_properties.json', 'tungsten')
   
   # Create analyzer with temperature-dependent properties
   analyzer = ThermalAnalysis(material=tungsten, use_temp_dependent=True)
   result = analyzer.run_analysis(10e6, 300)
   
   print(f"Max temperature: {result.max_temperature:.2f}°C")
   print(f"Iterations: {result.iterations}")
   print(f"Converged: {result.converged}")
   ```

   5. **Create Visualizations:**
   ```python
   cd calculations/python/test
   python test_comprehensive_temperature_dependency.py
   ```

### Running the Analysis

**Command Line:**
```
python calculations/python/test_integration.py
```
**Jupyter Notebook:**
```python
from calculations.python.thermal_analysis import ThermalAnalysis, MaterialLibrary
import matplotlib.pyplot as plt

# Temperature-dependent analysis
library = MaterialLibrary()
tungsten = library.load_from_json('tungsten_properties.json', 'tungsten')
analyzer = ThermalAnalysis(material=tungsten, use_temp_dependent=True)
result = analyzer.run_analysis(10e6, 300)

# Plot results
plt.plot(result.temperature_profile)
plt.show()
```

**Temperature-Dependent Analysis:**
```python
from calculations.python.thermal_analysis import ThermalAnalysis, MaterialLibrary

# Method 1: Load from file
library = MaterialLibrary()
material = library.load_from_json('tungsten_properties.json', 'tungsten')
analyzer = ThermalAnalysis(material=material, use_temp_dependent=True)

# Method 2: Use static method
analyzer = ThermalAnalysis.create_from_material_file(
    'tungsten_properties.json',
    material_name='tungsten',
    use_temp_dependent=True
)

# Method 3: Create programmatically
import thermal_analysis_py
material = thermal_analysis_py.MaterialProperties.tungsten()
analyzer = ThermalAnalysis(material=material, use_temp_dependent=True)

result = analyzer.run_analysis(heat_flux=10e6, coolant_temp=300)
```

**Advanced Features:**
```python
# Enable convergence diagnostics
analyzer.analyzer.set_store_convergence_history(True)
analyzer.analyzer.set_adaptive_iteration(True)
analyzer.analyzer.set_max_iterations(30)
analyzer.analyzer.set_convergence_tolerance(1e-5)

result = analyzer.run_analysis(10e6, 300)

# Access convergence history
if result.convergence_history:
    print(f"Convergence history: {result.convergence_history}")
    print(f"Final error: {result.final_error:.2e}")

# Access material properties
k_300 = material.thermal_conductivity_celsius(300)  # W/m·K
k_1000 = material.thermal_conductivity_celsius(1000)

# Extended properties (Phase 4)
if material.has_specific_heat():
    cp = material.specific_heat_celsius(1000)  # J/kg·K

if material.has_density():
    rho = material.density_celsius(1000)  # kg/m³
    alpha = material.thermal_diffusivity_celsius(1000)  # m²/s
```

## C++ Backend / Python Frontend Architecture

This experiment uses a hybrid architecture:
- **C++ Backend**: High-performance thermal calculations
- **Python Frontend**: Data visualization, analytics, and post-processing

### Building the C++ Module
**Windows:**
```
cd calculations/cpp

# Clean previous builds (optional)
Remove-Item -Recurse -Force build -ErrorAction SilentlyContinue

# Build the module
.\build.bat
```
**What the build script does:**
1. Verifies Python 3.12 is being used
2. Configures CMake with the correct Python executable
3. Downloads pybind11 automatically (via FetchContent)
4. Compiles the C++ module
5. Copies `thermal_analysis_py.pyd` and `python312.dll` to `calculations/python/`

**Build Output:**
- `calculations/python/thermal_analysis_py.pyd` - The compiled Python extension
- `calculations/python/python312.dll` - Python DLL (required for loading .pyd)

### Using the Module

**Basic Usage (Constant Properties):**

```python
from calculations.python.thermal_analysis import ThermalAnalysis

# Create analyzer with default parameters (tungsten)
analyzer = ThermalAnalysis(k=170.0, h=7000.0, thickness=0.01)

# Run analysis
result = analyzer.run_analysis(heat_flux=10e6, coolant_temp=300)  # 10 MW/m², 300°C

print(f"Max temperature: {result.max_temperature:.2f}°C")
print(f"Back surface temp: {result.back_surface_temp:.2f}°C")
print(f"Temperature drop: {result.temperature_drop:.2f}°C")
```

**Temperature-Dependent Usage:**

```python
from calculations.python.thermal_analysis import ThermalAnalysis, MaterialLibrary

# Load material with extended properties
library = MaterialLibrary()
tungsten = library.load_from_json('tungsten_properties.json', 'tungsten')

# Create analyzer with temperature-dependent properties
analyzer = ThermalAnalysis(material=tungsten, use_temp_dependent=True)

# Configure solver settings
analyzer.analyzer.set_store_convergence_history(True)
analyzer.analyzer.set_adaptive_iteration(True)

# Run analysis
result = analyzer.run_analysis(heat_flux=10e6, coolant_temp=300)

print(f"Max temperature: {result.max_temperature:.2f}°C")
print(f"Iterations: {result.iterations}")
print(f"Converged: {result.converged}")
print(f"Final error: {result.final_error:.2e}")

# Access material properties
print(f"k at 1000°C: {tungsten.thermal_conductivity_celsius(1000):.2f} W/m·K")
if tungsten.has_specific_heat():
    print(f"cp at 1000°C: {tungsten.specific_heat_celsius(1000):.2f} J/kg·K")
```

**Advanced Usage:**

```python
# Compute temperature profile
profile = analyzer.compute_profile(heat_flux=10e6, coolant_temp=300, n_points=100)

# Save results to CSV
analyzer.save_results(result, "results/analysis_output.csv")

# Get material properties
props = analyzer.get_properties()
print(props)
```

### Testing the Integration

**Run comprehensive test suite:**
```bash
cd calculations/python/test
python test_comprehensive_temperature_dependency.py
```

**Run individual phase tests:**
```bash
# Phase 1: Basic temperature-dependent properties
python test_temperature_dependent.py

# Phase 2: Enhanced solver diagnostics
python test_phase2_diagnostics.py

# Phase 3: Material loading from files
python test_phase3_material_loading.py

# Phase 4: Extended properties (cp, rho)
python test_phase4_extended_properties.py
```

### Example Output

**Constant Properties:**
```
=== Fusion Reactor First Wall Thermal Analysis ===
Heat Flux: 10.0 MW/m²
Wall Thickness: 1.0 cm
Thermal Conductivity: 170 W/m·K (constant)
Heat Transfer Coefficient: 7000 W/m²·K
Coolant Temperature: 300°C

Results:
Temperature drop across wall: 588.2°C
Back surface temperature: 1728.6°C
Maximum temperature (plasma-facing): 2316.8°C

WARNING: Maximum temperature exceeds typical tungsten operating limits (2000°C)
Consider: Enhanced cooling, thinner wall, or alternative materials
```

**Temperature-Dependent Properties:**
```
=== Fusion Reactor First Wall Thermal Analysis ===
Heat Flux: 10.0 MW/m²
Wall Thickness: 1.0 cm
Material: tungsten (temperature-dependent)
Heat Transfer Coefficient: 7000 W/m²·K
Coolant Temperature: 300°C

Results:
Temperature drop across wall: 723.3°C
Back surface temperature: 1728.6°C
Maximum temperature (plasma-facing): 2451.9°C
Iterations: 7
Converged: Yes
Final error: 3.45e-05

Material Properties:
  k at 300°C: 158.2 W/m·K
  k at 1000°C: 147.6 W/m·K
  k at 2000°C: 138.8 W/m·K
  cp at 1000°C: 155.2 J/kg·K
  ρ at 1000°C: 19250 kg/m³
```

## Troubleshooting

**Common Causes and Solutions:**

1. **Python Version Mismatch**
   - **Problem:** Module was built for Python 3.12, but you're using a different version
   - **Solution:**
     ```powershell
     python --version  # Verify it's 3.12.x
     # If not, rebuild with Python 3.12 or switch to Python 3.12
     ```

2. **Missing Python DLL**
   - **Problem:** `python312.dll` not found
   - **Solution:** Rebuild the module - the build script should copy the DLL automatically
     ```powershell
     cd calculations/cpp
     .\build.bat
     ```

3. **Missing Visual C++ Runtime**
   - **Problem:** Module requires Visual C++ Redistributables
   - **Solution:** Install Visual C++ Redistributables
     ```powershell
     winget install Microsoft.VCRedist.2015+.x64
     # Or download from: https://aka.ms/vs/17/release/vc_redist.x64.exe
     ```

4. **DLL Search Path Issues**
   - **Problem:** Windows can't find required DLLs
   - **Solution:** The `thermal_analysis.py` wrapper automatically adds necessary DLL directories. If issues persist:
     - Ensure `python312.dll` is in the same directory as `thermal_analysis_py.pyd`
     - Check that base Python installation's `DLLs` folder is accessible

### Build Issues

**CMake can't find Python 3.12:**
```powershell
# Explicitly specify Python executable
cd calculations/cpp/build
cmake .. -DPython_EXECUTABLE="C:\Path\To\Python312\python.exe"
```

**Module not found after build:**
- Check that the `.pyd` file was copied to `calculations/python/`
- Verify the build completed successfully
- Check `calculations/cpp/build/` for error messages

**Build script reports wrong Python version:**
- Ensure you're using Python 3.12: `python --version`
- If using a virtual environment, activate it before building
- If multiple Python versions are installed, use `py -3.12` to specify

### Verification Steps

If you encounter issues, run the diagnostic script:
```
cd calculations/python
python diagnose_import.py
```
This will check:
- Python version compatibility
- DLL file locations
- Visual C++ runtime availability
- Import capability

## Material Considerations

### Tungsten Properties
- **Melting point**: 3422°C
- **Recommended operating limit**: 1800-2000°C
- **Advantages**: High melting point, low sputtering, low tritium retention
- **Challenges**: Brittleness, recrystallization, neutron embrittlement

**Temperature-Dependent Behavior:**
- **Thermal Conductivity**: Decreases from ~170 W/m·K at 300°C to ~100 W/m·K at 2000°C
- **Specific Heat**: Increases from ~120 J/kg·K at 300°C to ~160 J/kg·K at 2000°C
- **Density**: Decreases slightly from ~19300 kg/m³ at 300°C to ~19200 kg/m³ at 2000°C (thermal expansion)

**Impact on Analysis:**
Using temperature-dependent properties typically results in:
- **Higher maximum temperatures** (5-15% increase) due to reduced thermal conductivity at high temperatures
- **Non-linear temperature profiles** through the wall
- **More accurate predictions** for extreme heat flux conditions

### Alternative Materials

The material library supports multiple materials:

- **Low-activation ferritic-martensitic steels** (`steel_properties.json`)
  - Lower thermal conductivity (~30 W/m·K)
  - Lower operating temperature limits (~600-800°C)
  - Better structural properties at lower temperatures

- **SiC/SiC composites** (`sic_composite_properties.json`)
  - Moderate thermal conductivity (~50 W/m·K)
  - Good radiation resistance
  - Low activation

- **Tungsten alloys** with improved ductility
  - Similar properties to pure tungsten
  - Better mechanical properties

### Material Selection Guidelines

1. **High heat flux (>8 MW/m²)**: Tungsten required for temperature resistance
2. **Moderate heat flux (4-8 MW/m²)**: Consider steel or composites
3. **Structural components**: Steel or composites preferred
4. **Temperature-dependent analysis**: Essential for accurate predictions above 1000°C

## Temperature Dependancy Implementation Phases

### Phase 1: Basic Temperature-Dependent Properties ✅
- Implemented polynomial-based thermal conductivity `k(T)`
- Iterative solver for temperature-dependent analysis
- Backward compatibility with constant properties

### Phase 2: Enhanced Solver ✅
- Improved convergence checking (absolute and relative error)
- Adaptive iteration near plasma surface
- Convergence history and diagnostics
- Configurable solver parameters

### Phase 3: Data Management ✅
- Material library system for loading from JSON files
- Support for multiple materials
- Temperature range validation
- Material metadata storage

### Phase 4: Extended Properties ✅
- Temperature-dependent specific heat capacity `cp(T)`
- Temperature-dependent density `ρ(T)`
- Thermal diffusivity calculation `α(T) = k(T) / [ρ(T) · cp(T)]`
- Complete material property framework

### Phase 5: Transient Thermal Analysis ✅
- Time-dependent heat equation solver: `ρcp · ∂T/∂t = k · ∂²T/∂x²`
- Explicit finite difference method with automatic time step calculation
- Startup analysis: Heat flux ramps from zero to operating value
- Shutdown analysis: Zero heat flux boundary with natural cooling
- Complete cycle modeling: Startup → Operation → Shutdown
- Blended boundary condition approach:
  - **Startup/Operation**: Heat flux boundary condition at plasma-facing surface
  - **Shutdown**: Zero gradient (insulated) boundary condition allowing natural cooling
- Temperature history tracking over time
- High-fidelity visualization capabilities

**Key Implementation Details:**
- Automatic time step calculation using CFL stability condition
- Temperature-dependent material properties (k, cp, ρ) during transient evolution
- Stable boundary conditions for both heating and cooling scenarios
- Support for time-varying heat flux and coolant temperature profiles

**Key Findings:**
- Startup: Wall temperature rises from initial (e.g., 300°C) to steady-state (e.g., ~2500°C) over ~100 seconds
- Shutdown: Wall cools from steady-state to near-coolant temperature over ~200 seconds
- Heating rates during startup: ~20-25°C/s (average)
- Cooling rates during shutdown: ~10-15°C/s (average)
- Temperature-dependent properties significantly affect transient response times

## Future Work

- [X] Implement temperature-dependent material properties
- [X] Add transient thermal analysis for startup/shutdown
- [ ] Include neutron damage modeling
- [ ] Optimize cooling channel design
- [ ] Perform uncertainty quantification
- [ ] Parametric analysis to assess alternative material selection (Likely End point for indy study) 
- [ ] Add 3D finite element analysis
- [ ] Support for Linux/macOS build systems

## Contributing

Contributions are welcome! Please see CONTRIBUTING.md for guidelines.

## References

1. ITER Physics Basis, Nuclear Fusion (2007)
2. Zinkle, S.J., & Snead, L.L. "Designing Radiation Resistance in Materials for Fusion Energy" Annual Review of Materials Research (2014)
3. Rieth, M., et al. "Recent progress in research on tungsten materials for nuclear fusion applications in Europe" Journal of Nuclear Materials (2013)

## License

MIT License - See LICENSE file for details

## Contact

For questions or collaboration opportunities, please open an issue or contact the repository maintainers.

---

**Disclaimer**: This analysis is for educational and research purposes. Actual fusion reactor design requires comprehensive multi-physics analysis, experimental validation, and adherence to nuclear safety standards.
```

```markdown
# Fusion Reactor First Wall Heat Flux and Material Selection

## Overview

This repository contains calculations and analysis for determining the maximum temperature in a tungsten first wall of a deuterium-tritium (D-T) fusion reactor under extreme heat flux conditions. The problem addresses one of the most critical engineering challenges in fusion energy: managing the extreme thermal and radiation environment at the plasma-facing components (PFCs).

This project uses a **C++ backend / Python frontend architecture** for high-performance thermal calculations with modern visualization and data analytics capabilities.

**✨ New Features:**
- **Temperature-Dependent Material Properties**: The analysis supports temperature-dependent material properties, including thermal conductivity, specific heat capacity, and density. This enables more accurate thermal analysis by accounting for how material properties change with temperature, which is critical for fusion reactor applications where temperature gradients can be extreme.
- **Transient Thermal Analysis**: Time-dependent analysis for reactor startup and shutdown scenarios, modeling the evolution of temperature profiles over time using explicit finite difference methods.

## Problem Description

### Scenario
A D-T fusion reactor operates at steady state with plasma generating significant heat flux onto the inner surface of the first wall. The first wall is constructed from tungsten tiles, which must withstand:
- High temperatures
- Intense neutron bombardment
- Localized peak heat flux of **10 MW/m²**
- Wall thickness: **1 cm** (0.01 m)

A coolant (e.g., pressurized helium) flows behind the first wall to extract heat.

### Objective
1. Determine the maximum temperature within the tungsten first wall
2. Assess if the temperature exceeds material limits
3. Consider long-term neutron-induced material degradation
4. Address remote maintenance requirements

## Key Engineering Challenges

### 1. Extreme Heat Flux
Plasma-facing components must handle heat loads significantly higher than conventional power plants, requiring:
- Advanced cooling systems
- Materials with high thermal conductivity
- Optimized heat transfer surfaces

### 2. Neutron Damage (Radiation Embrittlement)
High-energy neutrons cause:
- Atomic displacements
- Material embrittlement
- Swelling over time
- Reduced structural integrity and lifetime

### 3. Material Selection and Lifetime
Engineers must select materials (tungsten or low-activation alloys) that can survive these conditions for reasonable periods (months to years) to maintain economic viability.

### 4. Remote Handling
Due to radioactivity after neutron bombardment, all maintenance, inspection, and replacement must be performed by specialized robots, adding design complexity.

## Simplified Thermal Analysis

### Given Parameters

| Parameter | Symbol | Value | Units |
|-----------|--------|-------|-------|
| Peak heat flux | q" | 10 | MW/m² |
| Wall thickness | Δx | 1 | cm (0.01 m) |
| Thermal conductivity (tungsten) | k | 170 | W/m·K (constant) or k(T) (temperature-dependent) |
| Heat transfer coefficient | h | 7,000 | W/m²·K |
| Coolant temperature | T_coolant | (assumed) | °C or K |

### Temperature Calculations

#### Step 1: Temperature Drop Across the Wall

Using Fourier's law of heat conduction:

```
ΔT = (q" × Thickness) / k
```

Where:
- ΔT = temperature drop across the wall
- q" = heat flux (10 MW/m² = 10 × 10⁶ W/m²)
- Thickness = wall thickness (0.01 m)
- k = thermal conductivity (170 W/m·K)

#### Step 2: Back Surface Temperature (Coolant Interface)

Using Newton's Law of Cooling:

```
q" = h(T_wall_back - T_coolant)
```

Rearranging to solve for T_wall_back:

```
T_wall_back = T_coolant + (q" / h)
```

Where:
- h = heat transfer coefficient (7,000 W/m²·K)
- T_wall_back = temperature at the coolant-facing surface
- T_coolant = coolant temperature

#### Step 3: Maximum Temperature (Plasma-Facing Surface)

```
T_max = T_wall_back + ΔT
```

Or combining the equations:

```
T_max = T_coolant + (q" / h) + (q" × Thickness) / k
```

**Note:** The original analysis used constant material properties. The current implementation supports both constant and temperature-dependent properties for improved accuracy. When using temperature-dependent properties, the analysis employs an iterative solver to account for the non-linear relationship between temperature and material properties.

## Temperature-Dependent Material Properties

### Overview

Material properties in fusion reactors vary significantly with temperature. For example, tungsten's thermal conductivity decreases from ~170 W/m·K at 300°C to ~100 W/m·K at 2000°C. This temperature dependence significantly affects thermal analysis results, typically leading to 5-15% higher maximum temperatures compared to constant property analysis.

### Supported Properties

The implementation supports temperature-dependent:

1. **Thermal Conductivity** `k(T)` - Critical for heat conduction calculations
2. **Specific Heat Capacity** `cp(T)` - Important for transient analysis and thermal mass
3. **Density** `ρ(T)` - Accounts for thermal expansion effects
4. **Thermal Diffusivity** `α(T) = k(T) / [ρ(T) · cp(T)]` - Derived property for heat transfer analysis

### Property Representation

Material properties are represented as polynomial functions:
```
P(T) = a₀ + a₁T + a₂T² + a₃T³ + ...
```
where `T` is temperature in Kelvin.

### Material Library System

Materials can be loaded from JSON files with the following structure:

```json
{
    "material_name": {
        "name": "tungsten",
        "thermal_conductivity": {
            "type": "polynomial",
            "coefficients": [173.0, -0.032, 1.2e-5, -2.0e-9],
            "temperature_range": {
                "min": 300.0,
                "max": 2500.0,
                "unit": "Kelvin"
            }
        },
        "specific_heat": {
            "type": "polynomial",
            "coefficients": [120.0, 0.02, -5.0e-6, 1.0e-9]
        },
        "density": {
            "type": "polynomial",
            "coefficients": [19300.0, -0.5, 1.0e-4]
        }
    }
}
```

### Iterative Solver

For temperature-dependent properties, the analysis uses an iterative solver that:
- Starts with an initial temperature profile estimate
- Updates material properties based on local temperature
- Iterates until convergence (typically 5-10 iterations)
- Provides convergence diagnostics and history

**Convergence Criteria:**
- Relative error tolerance: 1e-4 (default)
- Maximum iterations: 20 (default)
- Adaptive iteration near plasma surface for improved accuracy

**Solver Features:**
- Enhanced convergence checking (absolute and relative error)
- Adaptive iteration in high-gradient regions
- Convergence history tracking
- Configurable solver parameters

## The Deeper Engineering Problem

This simplified calculation provides a first-order estimate, but the true challenge is far more complex:

### Real-World Complications
- **Thermal cycling**: Repeated heating and cooling during reactor operation
- **Radiation effects**: Neutron-induced changes to material properties
- **Complex geometry**: 3D heat transfer in non-uniform tile configurations
- **Hydrogen embrittlement**: Tritium and deuterium absorption
- **Massive forces**: Electromagnetic and mechanical stresses
- **Corrosive coolants**: Chemical compatibility issues

### Required Approach
Engineers must rely on:
- Multi-physics simulations combining thermal, structural, and radiation effects
- Data from smaller-scale experiments
- Conservative design margins
- Robust remote handling systems for frequent replacements

### Testing Limitations
No existing facility can fully replicate the combined, unprecedented conditions of a commercial fusion reactor, making this one of the greatest materials engineering challenges of our time.

## Repository Contents

```
.
├── README.md                       # This file
├── calculations/
│ ├── cpp/                          # C++ backend source code
│ │ ├── thermal_analysis.h          # Header file
│ │ ├── thermal_analysis.cpp        # Implementation
│ │ ├── material_properties.h       # Material properties class (Phase 1-4)
│ │ ├── material_properties.cpp     # Material properties implementation
│ │ ├── bindings.cpp                # Python bindings (pybind11)
│ │ ├── CMakeLists.txt              # CMake build configuration
│ │ ├── build.bat                   # Windows build script
│ │ └── build/                      # Build directory (generated, gitignored)
│ ├── python/                       # Python frontend
│ │ ├── thermal_analysis.py         # Python wrapper interface
│ │ ├── material_library.py         # Material library for loading from files (Phase 3)
│ │ ├── thermal_analysis_py.pyd     # Compiled C++ module (built)
│ │ ├── python312.dll               # Python DLL (copied during build)
│ │ ├── __init__.py
│ │ └── test/                       # Test scripts
│ │   ├── test_temperature_dependent.py      # Phase 1 test
│ │   ├── test_phase2_diagnostics.py          # Phase 2 test
│ │   ├── test_phase3_material_loading.py     # Phase 3 test
│ │   ├── test_phase4_extended_properties.py  # Phase 4 test
│ │   └── test_comprehensive_temperature_dependency.py  # Comprehensive test
│ └── results/                      # Output data and plots
├── data/
│ ├── input/                        # Input data files
│ │ └── materials/                  # Material property JSON files
│ │   ├── tungsten_properties.json  # Tungsten with extended properties
│ │   ├── steel_properties.json     # Steel materials
│ │   └── sic_composite_properties.json  # SiC composite
│ └── output/                       # Generated data files
├── docs/
│ ├── problem_statement.md          # Detailed problem description
│ ├── theory.md                     # Heat transfer theory and equations
│ └── references.bib                # Academic references
├── visualization/
│ ├── plot_temperature.py           # Plot temperature profiles
│ ├── data_analytics.py             # Data analysis and post-processing
│ └── test_visualization.py         # Visualization tests
└── requirements.txt                # Python dependencies
```


## System Requirements

- **Operating System:** Windows 10/11 (64-bit)
- **Python:** 3.12.x (required - module is built for Python 3.12)
- **Compiler:** MSVC 2019 or later (comes with Visual Studio)
- **Build Tools:** CMake 3.15+
- **Memory:** 4GB RAM minimum
- **Disk Space:** ~500MB for build artifacts

**Note for Linux/macOS users:** The current build system is Windows-specific. For Linux/macOS, you'll need to:
- Modify `build.bat` to a shell script
- Adjust CMake paths for Unix systems
- Ensure Python 3.12 development headers are installed

## Prerequisites

### Required Software

**Python 3.12** (required - module is built for Python 3.12)
python --version  # Must be 3.12.x**CMake 3.15 or later**
- Download from: https://cmake.org/download/
- Or install via: `winget install Kitware.CMake`

**Visual Studio 2019 or later** (with C++ build tools)
- Includes MSVC compiler
- Visual C++ Redistributables (usually installed with Visual Studio)

**Visual C++ Redistributables** (if not installed with Visual Studio)hell
winget install Microsoft.VCRedist.2015+.x64
# Or download from: https://aka.ms/vs/17/release/vc_redist.x64.exe### 

Python Packages
```
pip install -r requirements.txt
# or
pip install numpy matplotlib pandas scipy pybind11
```
**Verify Python Version:**
```
python --version  # Must be 3.12.x
```
**Note:** The C++ module (`thermal_analysis_py.pyd`) is compiled for Python 3.12. If you're using a different Python version, you'll need to rebuild the module (see Building section).

## Usage

### Quick Start

1. **Install Dependencies:**
   ```
   pip install -r requirements.txt

   ```
   2. **Build C++ Module (if not already built):**
   ```
   cd calculations/cpp
   .\build.bat
   ```
   3. **Run Analysis (Constant Properties):**
   ```python
   from calculations.python.thermal_analysis import ThermalAnalysis
   
   analyzer = ThermalAnalysis()
   result = analyzer.run_analysis(10e6, 300)  # 10 MW/m², 300°C
   print(f"Max temperature: {result.max_temperature:.2f}°C")
   ```

   4. **Run Analysis (Temperature-Dependent Properties):**
   ```python
   from calculations.python.thermal_analysis import ThermalAnalysis, MaterialLibrary
   
   # Load material from file
   library = MaterialLibrary()
   tungsten = library.load_from_json('tungsten_properties.json', 'tungsten')
   
   # Create analyzer with temperature-dependent properties
   analyzer = ThermalAnalysis(material=tungsten, use_temp_dependent=True)
   result = analyzer.run_analysis(10e6, 300)
   
   print(f"Max temperature: {result.max_temperature:.2f}°C")
   print(f"Iterations: {result.iterations}")
   print(f"Converged: {result.converged}")
   ```

   5. **Create Visualizations:**
   ```python
   cd calculations/python/test
   python test_comprehensive_temperature_dependency.py
   ```

### Running the Analysis

**Command Line:**
```
python calculations/python/test_integration.py
```
**Jupyter Notebook:**
```python
from calculations.python.thermal_analysis import ThermalAnalysis, MaterialLibrary
import matplotlib.pyplot as plt

# Temperature-dependent analysis
library = MaterialLibrary()
tungsten = library.load_from_json('tungsten_properties.json', 'tungsten')
analyzer = ThermalAnalysis(material=tungsten, use_temp_dependent=True)
result = analyzer.run_analysis(10e6, 300)

# Plot results
plt.plot(result.temperature_profile)
plt.show()
```

**Temperature-Dependent Analysis:**
```python
from calculations.python.thermal_analysis import ThermalAnalysis, MaterialLibrary

# Method 1: Load from file
library = MaterialLibrary()
material = library.load_from_json('tungsten_properties.json', 'tungsten')
analyzer = ThermalAnalysis(material=material, use_temp_dependent=True)

# Method 2: Use static method
analyzer = ThermalAnalysis.create_from_material_file(
    'tungsten_properties.json',
    material_name='tungsten',
    use_temp_dependent=True
)

# Method 3: Create programmatically
import thermal_analysis_py
material = thermal_analysis_py.MaterialProperties.tungsten()
analyzer = ThermalAnalysis(material=material, use_temp_dependent=True)

result = analyzer.run_analysis(heat_flux=10e6, coolant_temp=300)
```

**Advanced Features:**
```python
# Enable convergence diagnostics
analyzer.analyzer.set_store_convergence_history(True)
analyzer.analyzer.set_adaptive_iteration(True)
analyzer.analyzer.set_max_iterations(30)
analyzer.analyzer.set_convergence_tolerance(1e-5)

result = analyzer.run_analysis(10e6, 300)

# Access convergence history
if result.convergence_history:
    print(f"Convergence history: {result.convergence_history}")
    print(f"Final error: {result.final_error:.2e}")

# Access material properties
k_300 = material.thermal_conductivity_celsius(300)  # W/m·K
k_1000 = material.thermal_conductivity_celsius(1000)

# Extended properties (Phase 4)
if material.has_specific_heat():
    cp = material.specific_heat_celsius(1000)  # J/kg·K

if material.has_density():
    rho = material.density_celsius(1000)  # kg/m³
    alpha = material.thermal_diffusivity_celsius(1000)  # m²/s
```

## C++ Backend / Python Frontend Architecture

This experiment uses a hybrid architecture:
- **C++ Backend**: High-performance thermal calculations
- **Python Frontend**: Data visualization, analytics, and post-processing

### Building the C++ Module
**Windows:**
```
cd calculations/cpp

# Clean previous builds (optional)
Remove-Item -Recurse -Force build -ErrorAction SilentlyContinue

# Build the module
.\build.bat
```
**What the build script does:**
1. Verifies Python 3.12 is being used
2. Configures CMake with the correct Python executable
3. Downloads pybind11 automatically (via FetchContent)
4. Compiles the C++ module
5. Copies `thermal_analysis_py.pyd` and `python312.dll` to `calculations/python/`

**Build Output:**
- `calculations/python/thermal_analysis_py.pyd` - The compiled Python extension
- `calculations/python/python312.dll` - Python DLL (required for loading .pyd)

### Using the Module

**Basic Usage (Constant Properties):**

```python
from calculations.python.thermal_analysis import ThermalAnalysis

# Create analyzer with default parameters (tungsten)
analyzer = ThermalAnalysis(k=170.0, h=7000.0, thickness=0.01)

# Run analysis
result = analyzer.run_analysis(heat_flux=10e6, coolant_temp=300)  # 10 MW/m², 300°C

print(f"Max temperature: {result.max_temperature:.2f}°C")
print(f"Back surface temp: {result.back_surface_temp:.2f}°C")
print(f"Temperature drop: {result.temperature_drop:.2f}°C")
```

**Temperature-Dependent Usage:**

```python
from calculations.python.thermal_analysis import ThermalAnalysis, MaterialLibrary

# Load material with extended properties
library = MaterialLibrary()
tungsten = library.load_from_json('tungsten_properties.json', 'tungsten')

# Create analyzer with temperature-dependent properties
analyzer = ThermalAnalysis(material=tungsten, use_temp_dependent=True)

# Configure solver settings
analyzer.analyzer.set_store_convergence_history(True)
analyzer.analyzer.set_adaptive_iteration(True)

# Run analysis
result = analyzer.run_analysis(heat_flux=10e6, coolant_temp=300)

print(f"Max temperature: {result.max_temperature:.2f}°C")
print(f"Iterations: {result.iterations}")
print(f"Converged: {result.converged}")
print(f"Final error: {result.final_error:.2e}")

# Access material properties
print(f"k at 1000°C: {tungsten.thermal_conductivity_celsius(1000):.2f} W/m·K")
if tungsten.has_specific_heat():
    print(f"cp at 1000°C: {tungsten.specific_heat_celsius(1000):.2f} J/kg·K")
```

**Advanced Usage:**

```python
# Compute temperature profile
profile = analyzer.compute_profile(heat_flux=10e6, coolant_temp=300, n_points=100)

# Save results to CSV
analyzer.save_results(result, "results/analysis_output.csv")

# Get material properties
props = analyzer.get_properties()
print(props)
```

### Testing the Integration

**Run comprehensive test suite:**
```bash
cd calculations/python/test
python test_comprehensive_temperature_dependency.py
```

**Run individual phase tests:**
```bash
# Phase 1: Basic temperature-dependent properties
python test_temperature_dependent.py

# Phase 2: Enhanced solver diagnostics
python test_phase2_diagnostics.py

# Phase 3: Material loading from files
python test_phase3_material_loading.py

# Phase 4: Extended properties (cp, rho)
python test_phase4_extended_properties.py
```

### Example Output

**Constant Properties:**
```
=== Fusion Reactor First Wall Thermal Analysis ===
Heat Flux: 10.0 MW/m²
Wall Thickness: 1.0 cm
Thermal Conductivity: 170 W/m·K (constant)
Heat Transfer Coefficient: 7000 W/m²·K
Coolant Temperature: 300°C

Results:
Temperature drop across wall: 588.2°C
Back surface temperature: 1728.6°C
Maximum temperature (plasma-facing): 2316.8°C

WARNING: Maximum temperature exceeds typical tungsten operating limits (2000°C)
Consider: Enhanced cooling, thinner wall, or alternative materials
```

**Temperature-Dependent Properties:**
```
=== Fusion Reactor First Wall Thermal Analysis ===
Heat Flux: 10.0 MW/m²
Wall Thickness: 1.0 cm
Material: tungsten (temperature-dependent)
Heat Transfer Coefficient: 7000 W/m²·K
Coolant Temperature: 300°C

Results:
Temperature drop across wall: 723.3°C
Back surface temperature: 1728.6°C
Maximum temperature (plasma-facing): 2451.9°C
Iterations: 7
Converged: Yes
Final error: 3.45e-05

Material Properties:
  k at 300°C: 158.2 W/m·K
  k at 1000°C: 147.6 W/m·K
  k at 2000°C: 138.8 W/m·K
  cp at 1000°C: 155.2 J/kg·K
  ρ at 1000°C: 19250 kg/m³
```

## Troubleshooting

**Common Causes and Solutions:**

1. **Python Version Mismatch**
   - **Problem:** Module was built for Python 3.12, but you're using a different version
   - **Solution:**
     ```powershell
     python --version  # Verify it's 3.12.x
     # If not, rebuild with Python 3.12 or switch to Python 3.12
     ```

2. **Missing Python DLL**
   - **Problem:** `python312.dll` not found
   - **Solution:** Rebuild the module - the build script should copy the DLL automatically
     ```powershell
     cd calculations/cpp
     .\build.bat
     ```

3. **Missing Visual C++ Runtime**
   - **Problem:** Module requires Visual C++ Redistributables
   - **Solution:** Install Visual C++ Redistributables
     ```powershell
     winget install Microsoft.VCRedist.2015+.x64
     # Or download from: https://aka.ms/vs/17/release/vc_redist.x64.exe
     ```

4. **DLL Search Path Issues**
   - **Problem:** Windows can't find required DLLs
   - **Solution:** The `thermal_analysis.py` wrapper automatically adds necessary DLL directories. If issues persist:
     - Ensure `python312.dll` is in the same directory as `thermal_analysis_py.pyd`
     - Check that base Python installation's `DLLs` folder is accessible

### Build Issues

**CMake can't find Python 3.12:**
```powershell
# Explicitly specify Python executable
cd calculations/cpp/build
cmake .. -DPython_EXECUTABLE="C:\Path\To\Python312\python.exe"
```

**Module not found after build:**
- Check that the `.pyd` file was copied to `calculations/python/`
- Verify the build completed successfully
- Check `calculations/cpp/build/` for error messages

**Build script reports wrong Python version:**
- Ensure you're using Python 3.12: `python --version`
- If using a virtual environment, activate it before building
- If multiple Python versions are installed, use `py -3.12` to specify

### Verification Steps

If you encounter issues, run the diagnostic script:
```
cd calculations/python
python diagnose_import.py
```
This will check:
- Python version compatibility
- DLL file locations
- Visual C++ runtime availability
- Import capability

## Material Considerations

### Tungsten Properties
- **Melting point**: 3422°C
- **Recommended operating limit**: 1800-2000°C
- **Advantages**: High melting point, low sputtering, low tritium retention
- **Challenges**: Brittleness, recrystallization, neutron embrittlement

**Temperature-Dependent Behavior:**
- **Thermal Conductivity**: Decreases from ~170 W/m·K at 300°C to ~100 W/m·K at 2000°C
- **Specific Heat**: Increases from ~120 J/kg·K at 300°C to ~160 J/kg·K at 2000°C
- **Density**: Decreases slightly from ~19300 kg/m³ at 300°C to ~19200 kg/m³ at 2000°C (thermal expansion)

**Impact on Analysis:**
Using temperature-dependent properties typically results in:
- **Higher maximum temperatures** (5-15% increase) due to reduced thermal conductivity at high temperatures
- **Non-linear temperature profiles** through the wall
- **More accurate predictions** for extreme heat flux conditions

### Alternative Materials

The material library supports multiple materials:

- **Low-activation ferritic-martensitic steels** (`steel_properties.json`)
  - Lower thermal conductivity (~30 W/m·K)
  - Lower operating temperature limits (~600-800°C)
  - Better structural properties at lower temperatures

- **SiC/SiC composites** (`sic_composite_properties.json`)
  - Moderate thermal conductivity (~50 W/m·K)
  - Good radiation resistance
  - Low activation

- **Tungsten alloys** with improved ductility
  - Similar properties to pure tungsten
  - Better mechanical properties

### Material Selection Guidelines

1. **High heat flux (>8 MW/m²)**: Tungsten required for temperature resistance
2. **Moderate heat flux (4-8 MW/m²)**: Consider steel or composites
3. **Structural components**: Steel or composites preferred
4. **Temperature-dependent analysis**: Essential for accurate predictions above 1000°C

## Temperature Dependancy Implementation Phases

### Phase 1: Basic Temperature-Dependent Properties ✅
- Implemented polynomial-based thermal conductivity `k(T)`
- Iterative solver for temperature-dependent analysis
- Backward compatibility with constant properties

### Phase 2: Enhanced Solver ✅
- Improved convergence checking (absolute and relative error)
- Adaptive iteration near plasma surface
- Convergence history and diagnostics
- Configurable solver parameters

### Phase 3: Data Management ✅
- Material library system for loading from JSON files
- Support for multiple materials
- Temperature range validation
- Material metadata storage

### Phase 4: Extended Properties ✅
- Temperature-dependent specific heat capacity `cp(T)`
- Temperature-dependent density `ρ(T)`
- Thermal diffusivity calculation `α(T) = k(T) / [ρ(T) · cp(T)]`
- Complete material property framework

### Phase 5: Transient Thermal Analysis ✅
- Time-dependent heat equation solver: `ρcp · ∂T/∂t = k · ∂²T/∂x²`
- Explicit finite difference method with automatic time step calculation
- Startup analysis: Heat flux ramps from zero to operating value
- Shutdown analysis: Zero heat flux boundary with natural cooling
- Complete cycle modeling: Startup → Operation → Shutdown
- Blended boundary condition approach:
  - **Startup/Operation**: Heat flux boundary condition at plasma-facing surface
  - **Shutdown**: Zero gradient (insulated) boundary condition allowing natural cooling
- Temperature history tracking over time
- High-fidelity visualization capabilities

**Key Implementation Details:**
- Automatic time step calculation using CFL stability condition
- Temperature-dependent material properties (k, cp, ρ) during transient evolution
- Stable boundary conditions for both heating and cooling scenarios
- Support for time-varying heat flux and coolant temperature profiles

**Key Findings:**
- Startup: Wall temperature rises from initial (e.g., 300°C) to steady-state (e.g., ~2500°C) over ~100 seconds
- Shutdown: Wall cools from steady-state to near-coolant temperature over ~200 seconds
- Heating rates during startup: ~20-25°C/s (average)
- Cooling rates during shutdown: ~10-15°C/s (average)
- Temperature-dependent properties significantly affect transient response times

## Future Work

- [X] Implement temperature-dependent material properties
- [X] Add transient thermal analysis for startup/shutdown
- [ ] Include neutron damage modeling
- [ ] Optimize cooling channel design
- [ ] Perform uncertainty quantification
- [ ] Parametric analysis to assess alternative material selection (Likely End point for indy study) 
- [ ] Add 3D finite element analysis
- [ ] Support for Linux/macOS build systems

## Contributing

Contributions are welcome! Please see CONTRIBUTING.md for guidelines.

## References

1. ITER Physics Basis, Nuclear Fusion (2007)
2. Zinkle, S.J., & Snead, L.L. "Designing Radiation Resistance in Materials for Fusion Energy" Annual Review of Materials Research (2014)
3. Rieth, M., et al. "Recent progress in research on tungsten materials for nuclear fusion applications in Europe" Journal of Nuclear Materials (2013)

## License

MIT License - See LICENSE file for details

## Contact

For questions or collaboration opportunities, please open an issue or contact the repository maintainers.

---

**Disclaimer**: This analysis is for educational and research purposes. Actual fusion reactor design requires comprehensive multi-physics analysis, experimental validation, and adherence to nuclear safety standards.
```

```markdown
# Fusion Reactor First Wall Heat Flux and Material Selection

## Overview

This repository contains calculations and analysis for determining the maximum temperature in a tungsten first wall of a deuterium-tritium (D-T) fusion reactor under extreme heat flux conditions. The problem addresses one of the most critical engineering challenges in fusion energy: managing the extreme thermal and radiation environment at the plasma-facing components (PFCs).

This project uses a **C++ backend / Python frontend architecture** for high-performance thermal calculations with modern visualization and data analytics capabilities.

**✨ New Features:**
- **Temperature-Dependent Material Properties**: The analysis supports temperature-dependent material properties, including thermal conductivity, specific heat capacity, and density. This enables more accurate thermal analysis by accounting for how material properties change with temperature, which is critical for fusion reactor applications where temperature gradients can be extreme.
- **Transient Thermal Analysis**: Time-dependent analysis for reactor startup and shutdown scenarios, modeling the evolution of temperature profiles over time using explicit finite difference methods.

## Problem Description

### Scenario
A D-T fusion reactor operates at steady state with plasma generating significant heat flux onto the inner surface of the first wall. The first wall is constructed from tungsten tiles, which must withstand:
- High temperatures
- Intense neutron bombardment
- Localized peak heat flux of **10 MW/m²**
- Wall thickness: **1 cm** (0.01 m)

A coolant (e.g., pressurized helium) flows behind the first wall to extract heat.

### Objective
1. Determine the maximum temperature within the tungsten first wall
2. Assess if the temperature exceeds material limits
3. Consider long-term neutron-induced material degradation
4. Address remote maintenance requirements

## Key Engineering Challenges

### 1. Extreme Heat Flux
Plasma-facing components must handle heat loads significantly higher than conventional power plants, requiring:
- Advanced cooling systems
- Materials with high thermal conductivity
- Optimized heat transfer surfaces

### 2. Neutron Damage (Radiation Embrittlement)
High-energy neutrons cause:
- Atomic displacements
- Material embrittlement
- Swelling over time
- Reduced structural integrity and lifetime

### 3. Material Selection and Lifetime
Engineers must select materials (tungsten or low-activation alloys) that can survive these conditions for reasonable periods (months to years) to maintain economic viability.

### 4. Remote Handling
Due to radioactivity after neutron bombardment, all maintenance, inspection, and replacement must be performed by specialized robots, adding design complexity.

## Simplified Thermal Analysis

### Given Parameters

| Parameter | Symbol | Value | Units |
|-----------|--------|-------|-------|
| Peak heat flux | q" | 10 | MW/m² |
| Wall thickness | Δx | 1 | cm (0.01 m) |
| Thermal conductivity (tungsten) | k | 170 | W/m·K (constant) or k(T) (temperature-dependent) |
| Heat transfer coefficient | h | 7,000 | W/m²·K |
| Coolant temperature | T_coolant | (assumed) | °C or K |

### Temperature Calculations

#### Step 1: Temperature Drop Across the Wall

Using Fourier's law of heat conduction:

```
ΔT = (q" × Thickness) / k
```

Where:
- ΔT = temperature drop across the wall
- q" = heat flux (10 MW/m² = 10 × 10⁶ W/m²)
- Thickness = wall thickness (0.01 m)
- k = thermal conductivity (170 W/m·K)

#### Step 2: Back Surface Temperature (Coolant Interface)

Using Newton's Law of Cooling:

```
q" = h(T_wall_back - T_coolant)
```

Rearranging to solve for T_wall_back:

```
T_wall_back = T_coolant + (q" / h)
```

Where:
- h = heat transfer coefficient (7,000 W/m²·K)
- T_wall_back = temperature at the coolant-facing surface
- T_coolant = coolant temperature

#### Step 3: Maximum Temperature (Plasma-Facing Surface)

```
T_max = T_wall_back + ΔT
```

Or combining the equations:

```
T_max = T_coolant + (q" / h) + (q" × Thickness) / k
```

**Note:** The original analysis used constant material properties. The current implementation supports both constant and temperature-dependent properties for improved accuracy. When using temperature-dependent properties, the analysis employs an iterative solver to account for the non-linear relationship between temperature and material properties.

## Temperature-Dependent Material Properties

### Overview

Material properties in fusion reactors vary significantly with temperature. For example, tungsten's thermal conductivity decreases from ~170 W/m·K at 300°C to ~100 W/m·K at 2000°C. This temperature dependence significantly affects thermal analysis results, typically leading to 5-15% higher maximum temperatures compared to constant property analysis.

### Supported Properties

The implementation supports temperature-dependent:

1. **Thermal Conductivity** `k(T)` - Critical for heat conduction calculations
2. **Specific Heat Capacity** `cp(T)` - Important for transient analysis and thermal mass
3. **Density** `ρ(T)` - Accounts for thermal expansion effects
4. **Thermal Diffusivity** `α(T) = k(T) / [ρ(T) · cp(T)]` - Derived property for heat transfer analysis

### Property Representation

Material properties are represented as polynomial functions:
```
P(T) = a₀ + a₁T + a₂T² + a₃T³ + ...
```
where `T` is temperature in Kelvin.

### Material Library System

Materials can be loaded from JSON files with the following structure:

```json
{
    "material_name": {
        "name": "tungsten",
        "thermal_conductivity": {
            "type": "polynomial",
            "coefficients": [173.0, -0.032, 1.2e-5, -2.0e-9],
            "temperature_range": {
                "min": 300.0,
                "max": 2500.0,
                "unit": "Kelvin"
            }
        },
        "specific_heat": {
            "type": "polynomial",
            "coefficients": [120.0, 0.02, -5.0e-6, 1.0e-9]
        },
        "density": {
            "type": "polynomial",
            "coefficients": [19300.0, -0.5, 1.0e-4]
        }
    }
}
```

### Iterative Solver

For temperature-dependent properties, the analysis uses an iterative solver that:
- Starts with an initial temperature profile estimate
- Updates material properties based on local temperature
- Iterates until convergence (typically 5-10 iterations)
- Provides convergence diagnostics and history

**Convergence Criteria:**
- Relative error tolerance: 1e-4 (default)
- Maximum iterations: 20 (default)
- Adaptive iteration near plasma surface for improved accuracy

**Solver Features:**
- Enhanced convergence checking (absolute and relative error)
- Adaptive iteration in high-gradient regions
- Convergence history tracking
- Configurable solver parameters

## The Deeper Engineering Problem

This simplified calculation provides a first-order estimate, but the true challenge is far more complex:

### Real-World Complications
- **Thermal cycling**: Repeated heating and cooling during reactor operation
- **Radiation effects**: Neutron-induced changes to material properties
- **Complex geometry**: 3D heat transfer in non-uniform tile configurations
- **Hydrogen embrittlement**: Tritium and deuterium absorption
- **Massive forces**: Electromagnetic and mechanical stresses
- **Corrosive coolants**: Chemical compatibility issues

### Required Approach
Engineers must rely on:
- Multi-physics simulations combining thermal, structural, and radiation effects
- Data from smaller-scale experiments
- Conservative design margins
- Robust remote handling systems for frequent replacements

### Testing Limitations
No existing facility can fully replicate the combined, unprecedented conditions of a commercial fusion reactor, making this one of the greatest materials engineering challenges of our time.

## Repository Contents

```
.
├── README.md                       # This file
├── calculations/
│ ├── cpp/                          # C++ backend source code
│ │ ├── thermal_analysis.h          # Header file
│ │ ├── thermal_analysis.cpp        # Implementation
│ │ ├── material_properties.h       # Material properties class (Phase 1-4)
│ │ ├── material_properties.cpp     # Material properties implementation
│ │ ├── bindings.cpp                # Python bindings (pybind11)
│ │ ├── CMakeLists.txt              # CMake build configuration
│ │ ├── build.bat                   # Windows build script
│ │ └── build/                      # Build directory (generated, gitignored)
│ ├── python/                       # Python frontend
│ │ ├── thermal_analysis.py         # Python wrapper interface
│ │ ├── material_library.py         # Material library for loading from files (Phase 3)
│ │ ├── thermal_analysis_py.pyd     # Compiled C++ module (built)
│ │ ├── python312.dll               # Python DLL (copied during build)
│ │ ├── __init__.py
│ │ └── test/                       # Test scripts
│ │   ├── test_temperature_dependent.py      # Phase 1 test
│ │   ├── test_phase2_diagnostics.py          # Phase 2 test
│ │   ├── test_phase3_material_loading.py     # Phase 3 test
│ │   ├── test_phase4_extended_properties.py  # Phase 4 test
│ │   ├── test_comprehensive_temperature_dependency.py  # Comprehensive test
│ │   └── test_transient_analysis.py  # Transient analysis test (Phase 5)
│ └── results/                      # Output data and plots
├── data/
│ ├── input/                        # Input data files
│ │ └── materials/                  # Material property JSON files
│ │   ├── tungsten_properties.json  # Tungsten with extended properties
│ │   ├── steel_properties.json     # Steel materials
│ │   └── sic_composite_properties.json  # SiC composite
│ └── output/                       # Generated data files
├── docs/
│ ├── problem_statement.md          # Detailed problem description
│ ├── theory.md                     # Heat transfer theory and equations
│ └── references.bib                # Academic references
├── visualization/
│ ├── plot_temperature.py           # Plot temperature profiles
│ ├── data_analytics.py             # Data analysis and post-processing
│ └── test_visualization.py         # Visualization tests
└── requirements.txt                # Python dependencies
```


## System Requirements

- **Operating System:** Windows 10/11 (64-bit)
- **Python:** 3.12.x (required - module is built for Python 3.12)
- **Compiler:** MSVC 2019 or later (comes with Visual Studio)
- **Build Tools:** CMake 3.15+
- **Memory:** 4GB RAM minimum
- **Disk Space:** ~500MB for build artifacts

**Note for Linux/macOS users:** The current build system is Windows-specific. For Linux/macOS, you'll need to:
- Modify `build.bat` to a shell script
- Adjust CMake paths for Unix systems
- Ensure Python 3.12 development headers are installed

## Prerequisites

### Required Software

**Python 3.12** (required - module is built for Python 3.12)
python --version  # Must be 3.12.x**CMake 3.15 or later**
- Download from: https://cmake.org/download/
- Or install via: `winget install Kitware.CMake`

**Visual Studio 2019 or later** (with C++ build tools)
- Includes MSVC compiler
- Visual C++ Redistributables (usually installed with Visual Studio)

**Visual C++ Redistributables** (if not installed with Visual Studio)hell
winget install Microsoft.VCRedist.2015+.x64
# Or download from: https://aka.ms/vs/17/release/vc_redist.x64.exe### 

Python Packages
```
pip install -r requirements.txt
# or
pip install numpy matplotlib pandas scipy pybind11
```
**Verify Python Version:**
```
python --version  # Must be 3.12.x
```
**Note:** The C++ module (`thermal_analysis_py.pyd`) is compiled for Python 3.12. If you're using a different Python version, you'll need to rebuild the module (see Building section).

## Usage

### Quick Start

1. **Install Dependencies:**
   ```
   pip install -r requirements.txt

   ```
   2. **Build C++ Module (if not already built):**
   ```
   cd calculations/cpp
   .\build.bat
   ```
   3. **Run Analysis (Constant Properties):**
   ```python
   from calculations.python.thermal_analysis import ThermalAnalysis
   
   analyzer = ThermalAnalysis()
   result = analyzer.run_analysis(10e6, 300)  # 10 MW/m², 300°C
   print(f"Max temperature: {result.max_temperature:.2f}°C")
   ```

   4. **Run Analysis (Temperature-Dependent Properties):**
   ```python
   from calculations.python.thermal_analysis import ThermalAnalysis, MaterialLibrary
   
   # Load material from file
   library = MaterialLibrary()
   tungsten = library.load_from_json('tungsten_properties.json', 'tungsten')
   
   # Create analyzer with temperature-dependent properties
   analyzer = ThermalAnalysis(material=tungsten, use_temp_dependent=True)
   result = analyzer.run_analysis(10e6, 300)
   
   print(f"Max temperature: {result.max_temperature:.2f}°C")
   print(f"Iterations: {result.iterations}")
   print(f"Converged: {result.converged}")
   ```

   5. **Create Visualizations:**
   ```python
   cd calculations/python/test
   python test_comprehensive_temperature_dependency.py
   ```

### Running the Analysis

**Command Line:**
```
python calculations/python/test_integration.py
```
**Jupyter Notebook:**
```python
from calculations.python.thermal_analysis import ThermalAnalysis, MaterialLibrary
import matplotlib.pyplot as plt

# Temperature-dependent analysis
library = MaterialLibrary()
tungsten = library.load_from_json('tungsten_properties.json', 'tungsten')
analyzer = ThermalAnalysis(material=tungsten, use_temp_dependent=True)
result = analyzer.run_analysis(10e6, 300)

# Plot results
plt.plot(result.temperature_profile)
plt.show()
```

**Temperature-Dependent Analysis:**
```python
from calculations.python.thermal_analysis import ThermalAnalysis, MaterialLibrary

# Method 1: Load from file
library = MaterialLibrary()
material = library.load_from_json('tungsten_properties.json', 'tungsten')
analyzer = ThermalAnalysis(material=material, use_temp_dependent=True)

# Method 2: Use static method
analyzer = ThermalAnalysis.create_from_material_file(
    'tungsten_properties.json',
    material_name='tungsten',
    use_temp_dependent=True
)

# Method 3: Create programmatically
import thermal_analysis_py
material = thermal_analysis_py.MaterialProperties.tungsten()
analyzer = ThermalAnalysis(material=material, use_temp_dependent=True)

result = analyzer.run_analysis(heat_flux=10e6, coolant_temp=300)
```

**Advanced Features:**
```python
# Enable convergence diagnostics
analyzer.analyzer.set_store_convergence_history(True)
analyzer.analyzer.set_adaptive_iteration(True)
analyzer.analyzer.set_max_iterations(30)
analyzer.analyzer.set_convergence_tolerance(1e-5)

result = analyzer.run_analysis(10e6, 300)

# Access convergence history
if result.convergence_history:
    print(f"Convergence history: {result.convergence_history}")
    print(f"Final error: {result.final_error:.2e}")

# Access material properties
k_300 = material.thermal_conductivity_celsius(300)  # W/m·K
k_1000 = material.thermal_conductivity_celsius(1000)

# Extended properties (Phase 4)
if material.has_specific_heat():
    cp = material.specific_heat_celsius(1000)  # J/kg·K

if material.has_density():
    rho = material.density_celsius(1000)  # kg/m³
    alpha = material.thermal_diffusivity_celsius(1000)  # m²/s
```

## C++ Backend / Python Frontend Architecture

This experiment uses a hybrid architecture:
- **C++ Backend**: High-performance thermal calculations
- **Python Frontend**: Data visualization, analytics, and post-processing

### Building the C++ Module
**Windows:**
```
cd calculations/cpp

# Clean previous builds (optional)
Remove-Item -Recurse -Force build -ErrorAction SilentlyContinue

# Build the module
.\build.bat
```
**What the build script does:**
1. Verifies Python 3.12 is being used
2. Configures CMake with the correct Python executable
3. Downloads pybind11 automatically (via FetchContent)
4. Compiles the C++ module
5. Copies `thermal_analysis_py.pyd` and `python312.dll` to `calculations/python/`

**Build Output:**
- `calculations/python/thermal_analysis_py.pyd` - The compiled Python extension
- `calculations/python/python312.dll` - Python DLL (required for loading .pyd)

### Using the Module

**Basic Usage (Constant Properties):**

```python
from calculations.python.thermal_analysis import ThermalAnalysis

# Create analyzer with default parameters (tungsten)
analyzer = ThermalAnalysis(k=170.0, h=7000.0, thickness=0.01)

# Run analysis
result = analyzer.run_analysis(heat_flux=10e6, coolant_temp=300)  # 10 MW/m², 300°C

print(f"Max temperature: {result.max_temperature:.2f}°C")
print(f"Back surface temp: {result.back_surface_temp:.2f}°C")
print(f"Temperature drop: {result.temperature_drop:.2f}°C")
```

**Temperature-Dependent Usage:**

```python
from calculations.python.thermal_analysis import ThermalAnalysis, MaterialLibrary

# Load material with extended properties
library = MaterialLibrary()
tungsten = library.load_from_json('tungsten_properties.json', 'tungsten')

# Create analyzer with temperature-dependent properties
analyzer = ThermalAnalysis(material=tungsten, use_temp_dependent=True)

# Configure solver settings
analyzer.analyzer.set_store_convergence_history(True)
analyzer.analyzer.set_adaptive_iteration(True)

# Run analysis
result = analyzer.run_analysis(heat_flux=10e6, coolant_temp=300)

print(f"Max temperature: {result.max_temperature:.2f}°C")
print(f"Iterations: {result.iterations}")
print(f"Converged: {result.converged}")
print(f"Final error: {result.final_error:.2e}")

# Access material properties
print(f"k at 1000°C: {tungsten.thermal_conductivity_celsius(1000):.2f} W/m·K")
if tungsten.has_specific_heat():
    print(f"cp at 1000°C: {tungsten.specific_heat_celsius(1000):.2f} J/kg·K")
```

**Advanced Usage:**

```python
# Compute temperature profile
profile = analyzer.compute_profile(heat_flux=10e6, coolant_temp=300, n_points=100)

# Save results to CSV
analyzer.save_results(result, "results/analysis_output.csv")

# Get material properties
props = analyzer.get_properties()
print(props)
```

### Testing the Integration

**Run comprehensive test suite:**
```bash
cd calculations/python/test
python test_comprehensive_temperature_dependency.py
```

**Run individual phase tests:**
```bash
# Phase 1: Basic temperature-dependent properties
python test_temperature_dependent.py

# Phase 2: Enhanced solver diagnostics
python test_phase2_diagnostics.py

# Phase 3: Material loading from files
python test_phase3_material_loading.py

# Phase 4: Extended properties (cp, rho)
python test_phase4_extended_properties.py
```

### Example Output

**Constant Properties:**
```
=== Fusion Reactor First Wall Thermal Analysis ===
Heat Flux: 10.0 MW/m²
Wall Thickness: 1.0 cm
Thermal Conductivity: 170 W/m·K (constant)
Heat Transfer Coefficient: 7000 W/m²·K
Coolant Temperature: 300°C

Results:
Temperature drop across wall: 588.2°C
Back surface temperature: 1728.6°C
Maximum temperature (plasma-facing): 2316.8°C

WARNING: Maximum temperature exceeds typical tungsten operating limits (2000°C)
Consider: Enhanced cooling, thinner wall, or alternative materials
```

**Temperature-Dependent Properties:**
```
=== Fusion Reactor First Wall Thermal Analysis ===
Heat Flux: 10.0 MW/m²
Wall Thickness: 1.0 cm
Material: tungsten (temperature-dependent)
Heat Transfer Coefficient: 7000 W/m²·K
Coolant Temperature: 300°C

Results:
Temperature drop across wall: 723.3°C
Back surface temperature: 1728.6°C
Maximum temperature (plasma-facing): 2451.9°C
Iterations: 7
Converged: Yes
Final error: 3.45e-05

Material Properties:
  k at 300°C: 158.2 W/m·K
  k at 1000°C: 147.6 W/m·K
  k at 2000°C: 138.8 W/m·K
  cp at 1000°C: 155.2 J/kg·K
  ρ at 1000°C: 19250 kg/m³
```

## Troubleshooting

**Common Causes and Solutions:**

1. **Python Version Mismatch**
   - **Problem:** Module was built for Python 3.12, but you're using a different version
   - **Solution:**
     ```powershell
     python --version  # Verify it's 3.12.x
     # If not, rebuild with Python 3.12 or switch to Python 3.12
     ```

2. **Missing Python DLL**
   - **Problem:** `python312.dll` not found
   - **Solution:** Rebuild the module - the build script should copy the DLL automatically
     ```powershell
     cd calculations/cpp
     .\build.bat
     ```

3. **Missing Visual C++ Runtime**
   - **Problem:** Module requires Visual C++ Redistributables
   - **Solution:** Install Visual C++ Redistributables
     ```powershell
     winget install Microsoft.VCRedist.2015+.x64
     # Or download from: https://aka.ms/vs/17/release/vc_redist.x64.exe
     ```

4. **DLL Search Path Issues**
   - **Problem:** Windows can't find required DLLs
   - **Solution:** The `thermal_analysis.py` wrapper automatically adds necessary DLL directories. If issues persist:
     - Ensure `python312.dll` is in the same directory as `thermal_analysis_py.pyd`
     - Check that base Python installation's `DLLs` folder is accessible

### Build Issues

**CMake can't find Python 3.12:**
```powershell
# Explicitly specify Python executable
cd calculations/cpp/build
cmake .. -DPython_EXECUTABLE="C:\Path\To\Python312\python.exe"
```

**Module not found after build:**
- Check that the `.pyd` file was copied to `calculations/python/`
- Verify the build completed successfully
- Check `calculations/cpp/build/` for error messages

**Build script reports wrong Python version:**
- Ensure you're using Python 3.12: `python --version`
- If using a virtual environment, activate it before building
- If multiple Python versions are installed, use `py -3.12` to specify

### Verification Steps

If you encounter issues, run the diagnostic script:
```
cd calculations/python
python diagnose_import.py
```
This will check:
- Python version compatibility
- DLL file locations
- Visual C++ runtime availability
- Import capability

## Material Considerations

### Tungsten Properties
- **Melting point**: 3422°C
- **Recommended operating limit**: 1800-2000°C
- **Advantages**: High melting point, low sputtering, low tritium retention
- **Challenges**: Brittleness, recrystallization, neutron embrittlement

**Temperature-Dependent Behavior:**
- **Thermal Conductivity**: Decreases from ~170 W/m·K at 300°C to ~100 W/m·K at 2000°C
- **Specific Heat**: Increases from ~120 J/kg·K at 300°C to ~160 J/kg·K at 2000°C
- **Density**: Decreases slightly from ~19300 kg/m³ at 300°C to ~19200 kg/m³ at 2000°C (thermal expansion)

**Impact on Analysis:**
Using temperature-dependent properties typically results in:
- **Higher maximum temperatures** (5-15% increase) due to reduced thermal conductivity at high temperatures
- **Non-linear temperature profiles** through the wall
- **More accurate predictions** for extreme heat flux conditions

### Alternative Materials

The material library supports multiple materials:

- **Low-activation ferritic-martensitic steels** (`steel_properties.json`)
  - Lower thermal conductivity (~30 W/m·K)
  - Lower operating temperature limits (~600-800°C)
  - Better structural properties at lower temperatures

- **SiC/SiC composites** (`sic_composite_properties.json`)
  - Moderate thermal conductivity (~50 W/m·K)
  - Good radiation resistance
  - Low activation

- **Tungsten alloys** with improved ductility
  - Similar properties to pure tungsten
  - Better mechanical properties

### Material Selection Guidelines

1. **High heat flux (>8 MW/m²)**: Tungsten required for temperature resistance
2. **Moderate heat flux (4-8 MW/m²)**: Consider steel or composites
3. **Structural components**: Steel or composites preferred
4. **Temperature-dependent analysis**: Essential for accurate predictions above 1000°C

## Temperature Dependancy Implementation Phases

### Phase 1: Basic Temperature-Dependent Properties ✅
- Implemented polynomial-based thermal conductivity `k(T)`
- Iterative solver for temperature-dependent analysis
- Backward compatibility with constant properties

### Phase 2: Enhanced Solver ✅
- Improved convergence checking (absolute and relative error)
- Adaptive iteration near plasma surface
- Convergence history and diagnostics
- Configurable solver parameters

### Phase 3: Data Management ✅
- Material library system for loading from JSON files
- Support for multiple materials
- Temperature range validation
- Material metadata storage

### Phase 4: Extended Properties ✅
- Temperature-dependent specific heat capacity `cp(T)`
- Temperature-dependent density `ρ(T)`
- Thermal diffusivity calculation `α(T) = k(T) / [ρ(T) · cp(T)]`
- Complete material property framework

### Phase 5: Transient Thermal Analysis ✅
- Time-dependent heat equation solver: `ρcp · ∂T/∂t = k · ∂²T/∂x²`
- Explicit finite difference method with automatic time step calculation
- Startup analysis: Heat flux ramps from zero to operating value
- Shutdown analysis: Zero heat flux boundary with natural cooling
- Complete cycle modeling: Startup → Operation → Shutdown
- Blended boundary condition approach:
  - **Startup/Operation**: Heat flux boundary condition at plasma-facing surface
  - **Shutdown**: Zero gradient (insulated) boundary condition allowing natural cooling
- Temperature history tracking over time
- High-fidelity visualization capabilities

**Key Implementation Details:**
- Automatic time step calculation using CFL stability condition
- Temperature-dependent material properties (k, cp, ρ) during transient evolution
- Stable boundary conditions for both heating and cooling scenarios
- Support for time-varying heat flux and coolant temperature profiles

**Key Findings:**
- Startup: Wall temperature rises from initial (e.g., 300°C) to steady-state (e.g., ~2500°C) over ~100 seconds
- Shutdown: Wall cools from steady-state to near-coolant temperature over ~200 seconds
- Heating rates during startup: ~20-25°C/s (average)
- Cooling rates during shutdown: ~10-15°C/s (average)
- Temperature-dependent properties significantly affect transient response times

## Future Work

- [X] Implement temperature-dependent material properties
- [X] Add transient thermal analysis for startup/shutdown
- [ ] Include neutron damage modeling
- [ ] Optimize cooling channel design
- [ ] Perform uncertainty quantification
- [ ] Parametric analysis to assess alternative material selection (Likely End point for indy study) 
- [ ] Add 3D finite element analysis
- [ ] Support for Linux/macOS build systems

## Contributing

Contributions are welcome! Please see CONTRIBUTING.md for guidelines.

## References

1. ITER Physics Basis, Nuclear Fusion (2007)
2. Zinkle, S.J., & Snead, L.L. "Designing Radiation Resistance in Materials for Fusion Energy" Annual Review of Materials Research (2014)
3. Rieth, M., et al. "Recent progress in research on tungsten materials for nuclear fusion applications in Europe" Journal of Nuclear Materials (2013)

## License

MIT License - See LICENSE file for details

## Contact

For questions or collaboration opportunities, please open an issue or contact the repository maintainers.

---

**Disclaimer**: This analysis is for educational and research purposes. Actual fusion reactor design requires comprehensive multi-physics analysis, experimental validation, and adherence to nuclear safety standards.
```

```markdown
# Fusion Reactor First Wall Heat Flux and Material Selection

## Overview

This repository contains calculations and analysis for determining the maximum temperature in a tungsten first wall of a deuterium-tritium (D-T) fusion reactor under extreme heat flux conditions. The problem addresses one of the most critical engineering challenges in fusion energy: managing the extreme thermal and radiation environment at the plasma-facing components (PFCs).

This project uses a **C++ backend / Python frontend architecture** for high-performance thermal calculations with modern visualization and data analytics capabilities.

**✨ New Features:**
- **Temperature-Dependent Material Properties**: The analysis supports temperature-dependent material properties, including thermal conductivity, specific heat capacity, and density. This enables more accurate thermal analysis by accounting for how material properties change with temperature, which is critical for fusion reactor applications where temperature gradients can be extreme.
- **Transient Thermal Analysis**: Time-dependent analysis for reactor startup and shutdown scenarios, modeling the evolution of temperature profiles over time using explicit finite difference methods.

## Problem Description

### Scenario
A D-T fusion reactor operates at steady state with plasma generating significant heat flux onto the inner surface of the first wall. The first wall is constructed from tungsten tiles, which must withstand:
- High temperatures
- Intense neutron bombardment
- Localized peak heat flux of **10 MW/m²**
- Wall thickness: **1 cm** (0.01 m)

A coolant (e.g., pressurized helium) flows behind the first wall to extract heat.

### Objective
1. Determine the maximum temperature within the tungsten first wall
2. Assess if the temperature exceeds material limits
3. Consider long-term neutron-induced material degradation
4. Address remote maintenance requirements

## Key Engineering Challenges

### 1. Extreme Heat Flux
Plasma-facing components must handle heat loads significantly higher than conventional power plants, requiring:
- Advanced cooling systems
- Materials with high thermal conductivity
- Optimized heat transfer surfaces

### 2. Neutron Damage (Radiation Embrittlement)
High-energy neutrons cause:
- Atomic displacements
- Material embrittlement
- Swelling over time
- Reduced structural integrity and lifetime

### 3. Material Selection and Lifetime
Engineers must select materials (tungsten or low-activation alloys) that can survive these conditions for reasonable periods (months to years) to maintain economic viability.

### 4. Remote Handling
Due to radioactivity after neutron bombardment, all maintenance, inspection, and replacement must be performed by specialized robots, adding design complexity.

## Simplified Thermal Analysis

### Given Parameters

| Parameter | Symbol | Value | Units |
|-----------|--------|-------|-------|
| Peak heat flux | q" | 10 | MW/m² |
| Wall thickness | Δx | 1 | cm (0.01 m) |
| Thermal conductivity (tungsten) | k | 170 | W/m·K (constant) or k(T) (temperature-dependent) |
| Heat transfer coefficient | h | 7,000 | W/m²·K |
| Coolant temperature | T_coolant | (assumed) | °C or K |

### Temperature Calculations

#### Step 1: Temperature Drop Across the Wall

Using Fourier's law of heat conduction:

```
ΔT = (q" × Thickness) / k
```

Where:
- ΔT = temperature drop across the wall
- q" = heat flux (10 MW/m² = 10 × 10⁶ W/m²)
- Thickness = wall thickness (0.01 m)
- k = thermal conductivity (170 W/m·K)

#### Step 2: Back Surface Temperature (Coolant Interface)

Using Newton's Law of Cooling:

```
q" = h(T_wall_back - T_coolant)
```

Rearranging to solve for T_wall_back:

```
T_wall_back = T_coolant + (q" / h)
```

Where:
- h = heat transfer coefficient (7,000 W/m²·K)
- T_wall_back = temperature at the coolant-facing surface
- T_coolant = coolant temperature

#### Step 3: Maximum Temperature (Plasma-Facing Surface)

```
T_max = T_wall_back + ΔT
```

Or combining the equations:

```
T_max = T_coolant + (q" / h) + (q" × Thickness) / k
```

**Note:** The original analysis used constant material properties. The current implementation supports both constant and temperature-dependent properties for improved accuracy. When using temperature-dependent properties, the analysis employs an iterative solver to account for the non-linear relationship between temperature and material properties.

## Temperature-Dependent Material Properties

### Overview

Material properties in fusion reactors vary significantly with temperature. For example, tungsten's thermal conductivity decreases from ~170 W/m·K at 300°C to ~100 W/m·K at 2000°C. This temperature dependence significantly affects thermal analysis results, typically leading to 5-15% higher maximum temperatures compared to constant property analysis.

### Supported Properties

The implementation supports temperature-dependent:

1. **Thermal Conductivity** `k(T)` - Critical for heat conduction calculations
2. **Specific Heat Capacity** `cp(T)` - Important for transient analysis and thermal mass
3. **Density** `ρ(T)` - Accounts for thermal expansion effects
4. **Thermal Diffusivity** `α(T) = k(T) / [ρ(T) · cp(T)]` - Derived property for heat transfer analysis

### Property Representation

Material properties are represented as polynomial functions:
```
P(T) = a₀ + a₁T + a₂T² + a₃T³ + ...
```
where `T` is temperature in Kelvin.

### Material Library System

Materials can be loaded from JSON files with the following structure:

```json
{
    "material_name": {
        "name": "tungsten",
        "thermal_conductivity": {
            "type": "polynomial",
            "coefficients": [173.0, -0.032, 1.2e-5, -2.0e-9],
            "temperature_range": {
                "min": 300.0,
                "max": 2500.0,
                "unit": "Kelvin"
            }
        },
        "specific_heat": {
            "type": "polynomial",
            "coefficients": [120.0, 0.02, -5.0e-6, 1.0e-9]
        },
        "density": {
            "type": "polynomial",
            "coefficients": [19300.0, -0.5, 1.0e-4]
        }
    }
}
```

### Iterative Solver

For temperature-dependent properties, the analysis uses an iterative solver that:
- Starts with an initial temperature profile estimate
- Updates material properties based on local temperature
- Iterates until convergence (typically 5-10 iterations)
- Provides convergence diagnostics and history

**Convergence Criteria:**
- Relative error tolerance: 1e-4 (default)
- Maximum iterations: 20 (default)
- Adaptive iteration near plasma surface for improved accuracy

**Solver Features:**
- Enhanced convergence checking (absolute and relative error)
- Adaptive iteration in high-gradient regions
- Convergence history tracking
- Configurable solver parameters

## The Deeper Engineering Problem

This simplified calculation provides a first-order estimate, but the true challenge is far more complex:

### Real-World Complications
- **Thermal cycling**: Repeated heating and cooling during reactor operation
- **Radiation effects**: Neutron-induced changes to material properties
- **Complex geometry**: 3D heat transfer in non-uniform tile configurations
- **Hydrogen embrittlement**: Tritium and deuterium absorption
- **Massive forces**: Electromagnetic and mechanical stresses
- **Corrosive coolants**: Chemical compatibility issues

### Required Approach
Engineers must rely on:
- Multi-physics simulations combining thermal, structural, and radiation effects
- Data from smaller-scale experiments
- Conservative design margins
- Robust remote handling systems for frequent replacements

### Testing Limitations
No existing facility can fully replicate the combined, unprecedented conditions of a commercial fusion reactor, making this one of the greatest materials engineering challenges of our time.

## Repository Contents

```
.
├── README.md                       # This file
├── calculations/
│ ├── cpp/                          # C++ backend source code
│ │ ├── thermal_analysis.h          # Header file
│ │ ├── thermal_analysis.cpp        # Implementation
│ │ ├── material_properties.h       # Material properties class (Phase 1-4)
│ │ ├── material_properties.cpp     # Material properties implementation
│ │ ├── bindings.cpp                # Python bindings (pybind11)
│ │ ├── CMakeLists.txt              # CMake build configuration
│ │ ├── build.bat                   # Windows build script
│ │ └── build/                      # Build directory (generated, gitignored)
│ ├── python/                       # Python frontend
│ │ ├── thermal_analysis.py         # Python wrapper interface
│ │ ├── material_library.py         # Material library for loading from files (Phase 3)
│ │ ├── thermal_analysis_py.pyd     # Compiled C++ module (built)
│ │ ├── python312.dll               # Python DLL (copied during build)
│ │ ├── __init__.py
│ │ └── test/                       # Test scripts
│ │   ├── test_temperature_dependent.py      # Phase 1 test
│ │   ├── test_phase2_diagnostics.py          # Phase 2 test
│ │   ├── test_phase3_material_loading.py     # Phase 3 test
│ │   ├── test_phase4_extended_properties.py  # Phase 4 test
│ │   ├── test_comprehensive_temperature_dependency.py  # Comprehensive test
│ │   └── test_transient_analysis.py  # Transient analysis test (Phase 5)
│ └── results/                      # Output data and plots
├── data/
│ ├── input/                        # Input data files
│ │ └── materials/                  # Material property JSON files
│ │   ├── tungsten_properties.json  # Tungsten with extended properties
│ │   ├── steel_properties.json     # Steel materials
│ │   └── sic_composite_properties.json  # SiC composite
│ └── output/                       # Generated data files
├── docs/
│ ├── problem_statement.md          # Detailed problem description
│ ├── theory.md                     # Heat transfer theory and equations
│ └── references.bib                # Academic references
├── visualization/
│ ├── plot_temperature.py           # Plot temperature profiles
│ ├── data_analytics.py             # Data analysis and post-processing
│ └── test_visualization.py         # Visualization tests
└── requirements.txt                # Python dependencies
```


## System Requirements

- **Operating System:** Windows 10/11 (64-bit)
- **Python:** 3.12.x (required - module is built for Python 3.12)
- **Compiler:** MSVC 2019 or later (comes with Visual Studio)
- **Build Tools:** CMake 3.15+
- **Memory:** 4GB RAM minimum
- **Disk Space:** ~500MB for build artifacts

**Note for Linux/macOS users:** The current build system is Windows-specific. For Linux/macOS, you'll need to:
- Modify `build.bat` to a shell script
- Adjust CMake paths for Unix systems
- Ensure Python 3.12 development headers are installed

## Prerequisites

### Required Software

**Python 3.12** (required - module is built for Python 3.12)
python --version  # Must be 3.12.x**CMake 3.15 or later**
- Download from: https://cmake.org/download/
- Or install via: `winget install Kitware.CMake`

**Visual Studio 2019 or later** (with C++ build tools)
- Includes MSVC compiler
- Visual C++ Redistributables (usually installed with Visual Studio)

**Visual C++ Redistributables** (if not installed with Visual Studio)hell
winget install Microsoft.VCRedist.2015+.x64
# Or download from: https://aka.ms/vs/17/release/vc_redist.x64.exe### 

Python Packages
```
pip install -r requirements.txt
# or
pip install numpy matplotlib pandas scipy pybind11
```
**Verify Python Version:**
```
python --version  # Must be 3.12.x
```
**Note:** The C++ module (`thermal_analysis_py.pyd`) is compiled for Python 3.12. If you're using a different Python version, you'll need to rebuild the module (see Building section).

## Usage

### Quick Start

1. **Install Dependencies:**
   ```
   pip install -r requirements.txt

   ```
   2. **Build C++ Module (if not already built):**
   ```
   cd calculations/cpp
   .\build.bat
   ```
   3. **Run Analysis (Constant Properties):**
   ```python
   from calculations.python.thermal_analysis import ThermalAnalysis
   
   analyzer = ThermalAnalysis()
   result = analyzer.run_analysis(10e6, 300)  # 10 MW/m², 300°C
   print(f"Max temperature: {result.max_temperature:.2f}°C")
   ```

   4. **Run Analysis (Temperature-Dependent Properties):**
   ```python
   from calculations.python.thermal_analysis import ThermalAnalysis, MaterialLibrary
   
   # Load material from file
   library = MaterialLibrary()
   tungsten = library.load_from_json('tungsten_properties.json', 'tungsten')
   
   # Create analyzer with temperature-dependent properties
   analyzer = ThermalAnalysis(material=tungsten, use_temp_dependent=True)
   result = analyzer.run_analysis(10e6, 300)
   
   print(f"Max temperature: {result.max_temperature:.2f}°C")
   print(f"Iterations: {result.iterations}")
   print(f"Converged: {result.converged}")
   ```

   5. **Create Visualizations:**
   ```python
   cd calculations/python/test
   python test_comprehensive_temperature_dependency.py
   ```

### Running the Analysis

**Command Line:**
```
python calculations/python/test_integration.py
```
**Jupyter Notebook:**
```python
from calculations.python.thermal_analysis import ThermalAnalysis, MaterialLibrary
import matplotlib.pyplot as plt

# Temperature-dependent analysis
library = MaterialLibrary()
tungsten = library.load_from_json('tungsten_properties.json', 'tungsten')
analyzer = ThermalAnalysis(material=tungsten, use_temp_dependent=True)
result = analyzer.run_analysis(10e6, 300)

# Plot results
plt.plot(result.temperature_profile)
plt.show()
```

**Temperature-Dependent Analysis:**
```python
from calculations.python.thermal_analysis import ThermalAnalysis, MaterialLibrary

# Method 1: Load from file
library = MaterialLibrary()
material = library.load_from_json('tungsten_properties.json', 'tungsten')
analyzer = ThermalAnalysis(material=material, use_temp_dependent=True)

# Method 2: Use static method
analyzer = ThermalAnalysis.create_from_material_file(
    'tungsten_properties.json',
    material_name='tungsten',
    use_temp_dependent=True
)

# Method 3: Create programmatically
import thermal_analysis_py
material = thermal_analysis_py.MaterialProperties.tungsten()
analyzer = ThermalAnalysis(material=material, use_temp_dependent=True)

result = analyzer.run_analysis(heat_flux=10e6, coolant_temp=300)
```

**Advanced Features:**
```python
# Enable convergence diagnostics
analyzer.analyzer.set_store_convergence_history(True)
analyzer.analyzer.set_adaptive_iteration(True)
analyzer.analyzer.set_max_iterations(30)
analyzer.analyzer.set_convergence_tolerance(1e-5)

result = analyzer.run_analysis(10e6, 300)

# Access convergence history
if result.convergence_history:
    print(f"Convergence history: {result.convergence_history}")
    print(f"Final error: {result.final_error:.2e}")

# Access material properties
k_300 = material.thermal_conductivity_celsius(300)  # W/m·K
k_1000 = material.thermal_conductivity_celsius(1000)

# Extended properties (Phase 4)
if material.has_specific_heat():
    cp = material.specific_heat_celsius(1000)  # J/kg·K

if material.has_density():
    rho = material.density_celsius(1000)  # kg/m³
    alpha = material.thermal_diffusivity_celsius(1000)  # m²/s
```

**Transient Thermal Analysis (Startup/Shutdown):**
```python
from calculations.python.thermal_analysis import ThermalAnalysis, MaterialLibrary

# Load material with extended properties (required for transient analysis)
library = MaterialLibrary()
tungsten = library.load_from_json('tungsten_properties.json', 'tungsten')
analyzer = ThermalAnalysis(material=tungsten, use_temp_dependent=True)

# Startup analysis: Heat flux ramps from 0 to 10 MW/m²
result_startup = analyzer.run_startup(
    initial_temp=300.0,      # Initial temperature (°C)
    heat_flux=10e6,          # Final heat flux (W/m²)
    coolant_temp=300.0,      # Coolant temperature (°C)
    total_time=100.0        # Simulation time (seconds)
)

# Shutdown analysis: Heat flux goes to zero, wall cools
result_shutdown = analyzer.run_shutdown(
    initial_temp=2450.0,     # Steady-state temperature (°C)
    coolant_temp=300.0,       # Coolant temperature (°C)
    total_time=200.0         # Simulation time (seconds)
)

# Custom transient analysis with time-varying boundary conditions
def heat_flux_profile(t):
    if t < 50:
        return 10e6 * (t / 50.0)  # Ramp up
    elif t < 150:
        return 10e6  # Steady operation
    else:
        return 10e6 * (1.0 - (t - 150) / 50.0)  # Ramp down

def coolant_temp_profile(t):
    return 300.0 + 50.0 * (1.0 - np.exp(-t / 20.0))  # Gradual warm-up

result_cycle = analyzer.run_transient_analysis(
    initial_temp=300.0,
    heat_flux_func=heat_flux_profile,
    coolant_temp_func=coolant_temp_profile,
    total_time=200.0
)

# Access results
print(f"Startup: Final temp = {result_startup.max_temperature_history[-1]:.1f}°C")
print(f"Shutdown: Final temp = {result_shutdown.max_temperature_history[-1]:.1f}°C")
print(f"Time points: {len(result_cycle.time_points)}")
```

## C++ Backend / Python Frontend Architecture

This experiment uses a hybrid architecture:
- **C++ Backend**: High-performance thermal calculations
- **Python Frontend**: Data visualization, analytics, and post-processing

### Building the C++ Module
**Windows:**
```
cd calculations/cpp

# Clean previous builds (optional)
Remove-Item -Recurse -Force build -ErrorAction SilentlyContinue

# Build the module
.\build.bat
```
**What the build script does:**
1. Verifies Python 3.12 is being used
2. Configures CMake with the correct Python executable
3. Downloads pybind11 automatically (via FetchContent)
4. Compiles the C++ module
5. Copies `thermal_analysis_py.pyd` and `python312.dll` to `calculations/python/`

**Build Output:**
- `calculations/python/thermal_analysis_py.pyd` - The compiled Python extension
- `calculations/python/python312.dll` - Python DLL (required for loading .pyd)

### Using the Module

**Basic Usage (Constant Properties):**

```python
from calculations.python.thermal_analysis import ThermalAnalysis

# Create analyzer with default parameters (tungsten)
analyzer = ThermalAnalysis(k=170.0, h=7000.0, thickness=0.01)

# Run analysis
result = analyzer.run_analysis(heat_flux=10e6, coolant_temp=300)  # 10 MW/m², 300°C

print(f"Max temperature: {result.max_temperature:.2f}°C")
print(f"Back surface temp: {result.back_surface_temp:.2f}°C")
print(f"Temperature drop: {result.temperature_drop:.2f}°C")
```

**Temperature-Dependent Usage:**

```python
from calculations.python.thermal_analysis import ThermalAnalysis, MaterialLibrary

# Load material with extended properties
library = MaterialLibrary()
tungsten = library.load_from_json('tungsten_properties.json', 'tungsten')

# Create analyzer with temperature-dependent properties
analyzer = ThermalAnalysis(material=tungsten, use_temp_dependent=True)

# Configure solver settings
analyzer.analyzer.set_store_convergence_history(True)
analyzer.analyzer.set_adaptive_iteration(True)

# Run analysis
result = analyzer.run_analysis(heat_flux=10e6, coolant_temp=300)

print(f"Max temperature: {result.max_temperature:.2f}°C")
print(f"Iterations: {result.iterations}")
print(f"Converged: {result.converged}")
print(f"Final error: {result.final_error:.2e}")

# Access material properties
print(f"k at 1000°C: {tungsten.thermal_conductivity_celsius(1000):.2f} W/m·K")
if tungsten.has_specific_heat():
    print(f"cp at 1000°C: {tungsten.specific_heat_celsius(1000):.2f} J/kg·K")
```

**Advanced Usage:**

```python
# Compute temperature profile
profile = analyzer.compute_profile(heat_flux=10e6, coolant_temp=300, n_points=100)

# Save results to CSV
analyzer.save_results(result, "results/analysis_output.csv")

# Get material properties
props = analyzer.get_properties()
print(props)
```

### Testing the Integration

**Run comprehensive test suite:**
```bash
cd calculations/python/test
python test_comprehensive_temperature_dependency.py
```

**Run individual phase tests:**
```bash
# Phase 1: Basic temperature-dependent properties
python test_temperature_dependent.py

# Phase 2: Enhanced solver diagnostics
python test_phase2_diagnostics.py

# Phase 3: Material loading from files
python test_phase3_material_loading.py

# Phase 4: Extended properties (cp, rho)
python test_phase4_extended_properties.py
```

### Example Output

**Constant Properties:**
```
=== Fusion Reactor First Wall Thermal Analysis ===
Heat Flux: 10.0 MW/m²
Wall Thickness: 1.0 cm
Thermal Conductivity: 170 W/m·K (constant)
Heat Transfer Coefficient: 7000 W/m²·K
Coolant Temperature: 300°C

Results:
Temperature drop across wall: 588.2°C
Back surface temperature: 1728.6°C
Maximum temperature (plasma-facing): 2316.8°C

WARNING: Maximum temperature exceeds typical tungsten operating limits (2000°C)
Consider: Enhanced cooling, thinner wall, or alternative materials
```

**Temperature-Dependent Properties:**
```
=== Fusion Reactor First Wall Thermal Analysis ===
Heat Flux: 10.0 MW/m²
Wall Thickness: 1.0 cm
Material: tungsten (temperature-dependent)
Heat Transfer Coefficient: 7000 W/m²·K
Coolant Temperature: 300°C

Results:
Temperature drop across wall: 723.3°C
Back surface temperature: 1728.6°C
Maximum temperature (plasma-facing): 2451.9°C
Iterations: 7
Converged: Yes
Final error: 3.45e-05

Material Properties:
  k at 300°C: 158.2 W/m·K
  k at 1000°C: 147.6 W/m·K
  k at 2000°C: 138.8 W/m·K
  cp at 1000°C: 155.2 J/kg·K
  ρ at 1000°C: 19250 kg/m³
```

## Troubleshooting

**Common Causes and Solutions:**

1. **Python Version Mismatch**
   - **Problem:** Module was built for Python 3.12, but you're using a different version
   - **Solution:**
     ```powershell
     python --version  # Verify it's 3.12.x
     # If not, rebuild with Python 3.12 or switch to Python 3.12
     ```

2. **Missing Python DLL**
   - **Problem:** `python312.dll` not found
   - **Solution:** Rebuild the module - the build script should copy the DLL automatically
     ```powershell
     cd calculations/cpp
     .\build.bat
     ```

3. **Missing Visual C++ Runtime**
   - **Problem:** Module requires Visual C++ Redistributables
   - **Solution:** Install Visual C++ Redistributables
     ```powershell
     winget install Microsoft.VCRedist.2015+.x64
     # Or download from: https://aka.ms/vs/17/release/vc_redist.x64.exe
     ```

4. **DLL Search Path Issues**
   - **Problem:** Windows can't find required DLLs
   - **Solution:** The `thermal_analysis.py` wrapper automatically adds necessary DLL directories. If issues persist:
     - Ensure `python312.dll` is in the same directory as `thermal_analysis_py.pyd`
     - Check that base Python installation's `DLLs` folder is accessible

### Build Issues

**CMake can't find Python 3.12:**
```powershell
# Explicitly specify Python executable
cd calculations/cpp/build
cmake .. -DPython_EXECUTABLE="C:\Path\To\Python312\python.exe"
```

**Module not found after build:**
- Check that the `.pyd` file was copied to `calculations/python/`
- Verify the build completed successfully
- Check `calculations/cpp/build/` for error messages

**Build script reports wrong Python version:**
- Ensure you're using Python 3.12: `python --version`
- If using a virtual environment, activate it before building
- If multiple Python versions are installed, use `py -3.12` to specify

### Verification Steps

If you encounter issues, run the diagnostic script:
```
cd calculations/python
python diagnose_import.py
```
This will check:
- Python version compatibility
- DLL file locations
- Visual C++ runtime availability
- Import capability

## Material Considerations

### Tungsten Properties
- **Melting point**: 3422°C
- **Recommended operating limit**: 1800-2000°C
- **Advantages**: High melting point, low sputtering, low tritium retention
- **Challenges**: Brittleness, recrystallization, neutron embrittlement

**Temperature-Dependent Behavior:**
- **Thermal Conductivity**: Decreases from ~170 W/m·K at 300°C to ~100 W/m·K at 2000°C
- **Specific Heat**: Increases from ~120 J/kg·K at 300°C to ~160 J/kg·K at 2000°C
- **Density**: Decreases slightly from ~19300 kg/m³ at 300°C to ~19200 kg/m³ at 2000°C (thermal expansion)

**Impact on Analysis:**
Using temperature-dependent properties typically results in:
- **Higher maximum temperatures** (5-15% increase) due to reduced thermal conductivity at high temperatures
- **Non-linear temperature profiles** through the wall
- **More accurate predictions** for extreme heat flux conditions

### Alternative Materials

The material library supports multiple materials:

- **Low-activation ferritic-martensitic steels** (`steel_properties.json`)
  - Lower thermal conductivity (~30 W/m·K)
  - Lower operating temperature limits (~600-800°C)
  - Better structural properties at lower temperatures

- **SiC/SiC composites** (`sic_composite_properties.json`)
  - Moderate thermal conductivity (~50 W/m·K)
  - Good radiation resistance
  - Low activation

- **Tungsten alloys** with improved ductility
  - Similar properties to pure tungsten
  - Better mechanical properties

### Material Selection Guidelines

1. **High heat flux (>8 MW/m²)**: Tungsten required for temperature resistance
2. **Moderate heat flux (4-8 MW/m²)**: Consider steel or composites
3. **Structural components**: Steel or composites preferred
4. **Temperature-dependent analysis**: Essential for accurate predictions above 1000°C

## Temperature Dependancy Implementation Phases

### Phase 1: Basic Temperature-Dependent Properties ✅
- Implemented polynomial-based thermal conductivity `k(T)`
- Iterative solver for temperature-dependent analysis
- Backward compatibility with constant properties

### Phase 2: Enhanced Solver ✅
- Improved convergence checking (absolute and relative error)
- Adaptive iteration near plasma surface
- Convergence history and diagnostics
- Configurable solver parameters

### Phase 3: Data Management ✅
- Material library system for loading from JSON files
- Support for multiple materials
- Temperature range validation
- Material metadata storage

### Phase 4: Extended Properties ✅
- Temperature-dependent specific heat capacity `cp(T)`
- Temperature-dependent density `ρ(T)`
- Thermal diffusivity calculation `α(T) = k(T) / [ρ(T) · cp(T)]`
- Complete material property framework

### Phase 5: Transient Thermal Analysis ✅
- Time-dependent heat equation solver: `ρcp · ∂T/∂t = k · ∂²T/∂x²`
- Explicit finite difference method with automatic time step calculation
- Startup analysis: Heat flux ramps from zero to operating value
- Shutdown analysis: Zero heat flux boundary with natural cooling
- Complete cycle modeling: Startup → Operation → Shutdown
- Blended boundary condition approach:
  - **Startup/Operation**: Heat flux boundary condition at plasma-facing surface
  - **Shutdown**: Zero gradient (insulated) boundary condition allowing natural cooling
- Temperature history tracking over time
- High-fidelity visualization capabilities

**Key Implementation Details:**
- Automatic time step calculation using CFL stability condition
- Temperature-dependent material properties (k, cp, ρ) during transient evolution
- Stable boundary conditions for both heating and cooling scenarios
- Support for time-varying heat flux and coolant temperature profiles

**Key Findings:**
- Startup: Wall temperature rises from initial (e.g., 300°C) to steady-state (e.g., ~2500°C) over ~100 seconds
- Shutdown: Wall cools from steady-state to near-coolant temperature over ~200 seconds
- Heating rates during startup: ~20-25°C/s (average)
- Cooling rates during shutdown: ~10-15°C/s (average)
- Temperature-dependent properties significantly affect transient response times

## Future Work

- [X] Implement temperature-dependent material properties
- [X] Add transient thermal analysis for startup/shutdown
- [ ] Include neutron damage modeling
- [ ] Optimize cooling channel design
- [ ] Perform uncertainty quantification
- [ ] Parametric analysis to assess alternative material selection (Likely End point for indy study) 
- [ ] Add 3D finite element analysis
- [ ] Support for Linux/macOS build systems

## Contributing

Contributions are welcome! Please see CONTRIBUTING.md for guidelines.

## References

1. ITER Physics Basis, Nuclear Fusion (2007)
2. Zinkle, S.J., & Snead, L.L. "Designing Radiation Resistance in Materials for Fusion Energy" Annual Review of Materials Research (2014)
3. Rieth, M., et al. "Recent progress in research on tungsten materials for nuclear fusion applications in Europe" Journal of Nuclear Materials (2013)

## License

MIT License - See LICENSE file for details

## Contact

For questions or collaboration opportunities, please open an issue or contact the repository maintainers.

---

**Disclaimer**: This analysis is for educational and research purposes. Actual fusion reactor design requires comprehensive multi-physics analysis, experimental validation, and adherence to nuclear safety standards.
```

```markdown
# Fusion Reactor First Wall Heat Flux and Material Selection

## Overview

This repository contains calculations and analysis for determining the maximum temperature in a tungsten first wall of a deuterium-tritium (D-T) fusion reactor under extreme heat flux conditions. The problem addresses one of the most critical engineering challenges in fusion energy: managing the extreme thermal and radiation environment at the plasma-facing components (PFCs).

This project uses a **C++ backend / Python frontend architecture** for high-performance thermal calculations with modern visualization and data analytics capabilities.

**✨ New Features:**
- **Temperature-Dependent Material Properties**: The analysis supports temperature-dependent material properties, including thermal conductivity, specific heat capacity, and density. This enables more accurate thermal analysis by accounting for how material properties change with temperature, which is critical for fusion reactor applications where temperature gradients can be extreme.
- **Transient Thermal Analysis**: Time-dependent analysis for reactor startup and shutdown scenarios, modeling the evolution of temperature profiles over time using explicit finite difference methods.

## Problem Description

### Scenario
A D-T fusion reactor operates at steady state with plasma generating significant heat flux onto the inner surface of the first wall. The first wall is constructed from tungsten tiles, which must withstand:
- High temperatures
- Intense neutron bombardment
- Localized peak heat flux of **10 MW/m²**
- Wall thickness: **1 cm** (0.01 m)

A coolant (e.g., pressurized helium) flows behind the first wall to extract heat.

### Objective
1. Determine the maximum temperature within the tungsten first wall
2. Assess if the temperature exceeds material limits
3. Consider long-term neutron-induced material degradation
4. Address remote maintenance requirements

## Key Engineering Challenges

### 1. Extreme Heat Flux
Plasma-facing components must handle heat loads significantly higher than conventional power plants, requiring:
- Advanced cooling systems
- Materials with high thermal conductivity
- Optimized heat transfer surfaces

### 2. Neutron Damage (Radiation Embrittlement)
High-energy neutrons cause:
- Atomic displacements
- Material embrittlement
- Swelling over time
- Reduced structural integrity and lifetime

### 3. Material Selection and Lifetime
Engineers must select materials (tungsten or low-activation alloys) that can survive these conditions for reasonable periods (months to years) to maintain economic viability.

### 4. Remote Handling
Due to radioactivity after neutron bombardment, all maintenance, inspection, and replacement must be performed by specialized robots, adding design complexity.

## Simplified Thermal Analysis

### Given Parameters

| Parameter | Symbol | Value | Units |
|-----------|--------|-------|-------|
| Peak heat flux | q" | 10 | MW/m² |
| Wall thickness | Δx | 1 | cm (0.01 m) |
| Thermal conductivity (tungsten) | k | 170 | W/m·K (constant) or k(T) (temperature-dependent) |
| Heat transfer coefficient | h | 7,000 | W/m²·K |
| Coolant temperature | T_coolant | (assumed) | °C or K |

### Temperature Calculations

#### Step 1: Temperature Drop Across the Wall

Using Fourier's law of heat conduction:

```
ΔT = (q" × Thickness) / k
```

Where:
- ΔT = temperature drop across the wall
- q" = heat flux (10 MW/m² = 10 × 10⁶ W/m²)
- Thickness = wall thickness (0.01 m)
- k = thermal conductivity (170 W/m·K)

#### Step 2: Back Surface Temperature (Coolant Interface)

Using Newton's Law of Cooling:

```
q" = h(T_wall_back - T_coolant)
```

Rearranging to solve for T_wall_back:

```
T_wall_back = T_coolant + (q" / h)
```

Where:
- h = heat transfer coefficient (7,000 W/m²·K)
- T_wall_back = temperature at the coolant-facing surface
- T_coolant = coolant temperature

#### Step 3: Maximum Temperature (Plasma-Facing Surface)

```
T_max = T_wall_back + ΔT
```

Or combining the equations:

```
T_max = T_coolant + (q" / h) + (q" × Thickness) / k
```

**Note:** The original analysis used constant material properties. The current implementation supports both constant and temperature-dependent properties for improved accuracy. When using temperature-dependent properties, the analysis employs an iterative solver to account for the non-linear relationship between temperature and material properties.

## Temperature-Dependent Material Properties

### Overview

Material properties in fusion reactors vary significantly with temperature. For example, tungsten's thermal conductivity decreases from ~170 W/m·K at 300°C to ~100 W/m·K at 2000°C. This temperature dependence significantly affects thermal analysis results, typically leading to 5-15% higher maximum temperatures compared to constant property analysis.

### Supported Properties

The implementation supports temperature-dependent:

1. **Thermal Conductivity** `k(T)` - Critical for heat conduction calculations
2. **Specific Heat Capacity** `cp(T)` - Important for transient analysis and thermal mass
3. **Density** `ρ(T)` - Accounts for thermal expansion effects
4. **Thermal Diffusivity** `α(T) = k(T) / [ρ(T) · cp(T)]` - Derived property for heat transfer analysis

### Property Representation

Material properties are represented as polynomial functions:
```
P(T) = a₀ + a₁T + a₂T² + a₃T³ + ...
```
where `T` is temperature in Kelvin.

### Material Library System

Materials can be loaded from JSON files with the following structure:

```json
{
    "material_name": {
        "name": "tungsten",
        "thermal_conductivity": {
            "type": "polynomial",
            "coefficients": [173.0, -0.032, 1.2e-5, -2.0e-9],
            "temperature_range": {
                "min": 300.0,
                "max": 2500.0,
                "unit": "Kelvin"
            }
        },
        "specific_heat": {
            "type": "polynomial",
            "coefficients": [120.0, 0.02, -5.0e-6, 1.0e-9]
        },
        "density": {
            "type": "polynomial",
            "coefficients": [19300.0, -0.5, 1.0e-4]
        }
    }
}
```

### Iterative Solver

For temperature-dependent properties, the analysis uses an iterative solver that:
- Starts with an initial temperature profile estimate
- Updates material properties based on local temperature
- Iterates until convergence (typically 5-10 iterations)
- Provides convergence diagnostics and history

**Convergence Criteria:**
- Relative error tolerance: 1e-4 (default)
- Maximum iterations: 20 (default)
- Adaptive iteration near plasma surface for improved accuracy

**Solver Features:**
- Enhanced convergence checking (absolute and relative error)
- Adaptive iteration in high-gradient regions
- Convergence history tracking
- Configurable solver parameters

## The Deeper Engineering Problem

This simplified calculation provides a first-order estimate, but the true challenge is far more complex:

### Real-World Complications
- **Thermal cycling**: Repeated heating and cooling during reactor operation
- **Radiation effects**: Neutron-induced changes to material properties
- **Complex geometry**: 3D heat transfer in non-uniform tile configurations
- **Hydrogen embrittlement**: Tritium and deuterium absorption
- **Massive forces**: Electromagnetic and mechanical stresses
- **Corrosive coolants**: Chemical compatibility issues

### Required Approach
Engineers must rely on:
- Multi-physics simulations combining thermal, structural, and radiation effects
- Data from smaller-scale experiments
- Conservative design margins
- Robust remote handling systems for frequent replacements

### Testing Limitations
No existing facility can fully replicate the combined, unprecedented conditions of a commercial fusion reactor, making this one of the greatest materials engineering challenges of our time.

## Repository Contents

```
.
├── README.md                       # This file
├── calculations/
│ ├── cpp/                          # C++ backend source code
│ │ ├── thermal_analysis.h          # Header file
│ │ ├── thermal_analysis.cpp        # Implementation
│ │ ├── material_properties.h       # Material properties class (Phase 1-4)
│ │ ├── material_properties.cpp     # Material properties implementation
│ │ ├── bindings.cpp                # Python bindings (pybind11)
│ │ ├── CMakeLists.txt              # CMake build configuration
│ │ ├── build.bat                   # Windows build script
│ │ └── build/                      # Build directory (generated, gitignored)
│ ├── python/                       # Python frontend
│ │ ├── thermal_analysis.py         # Python wrapper interface
│ │ ├── material_library.py         # Material library for loading from files (Phase 3)
│ │ ├── thermal_analysis_py.pyd     # Compiled C++ module (built)
│ │ ├── python312.dll               # Python DLL (copied during build)
│ │ ├── __init__.py
│ │ └── test/                       # Test scripts
│ │   ├── test_temperature_dependent.py      # Phase 1 test
│ │   ├── test_phase2_diagnostics.py          # Phase 2 test
│ │   ├── test_phase3_material_loading.py     # Phase 3 test
│ │   ├── test_phase4_extended_properties.py  # Phase 4 test
│ │   ├── test_comprehensive_temperature_dependency.py  # Comprehensive test
│ │   └── test_transient_analysis.py  # Transient analysis test (Phase 5)
│ └── results/                      # Output data and plots
├── data/
│ ├── input/                        # Input data files
│ │ └── materials/                  # Material property JSON files
│ │   ├── tungsten_properties.json  # Tungsten with extended properties
│ │   ├── steel_properties.json     # Steel materials
│ │   └── sic_composite_properties.json  # SiC composite
│ └── output/                       # Generated data files
├── docs/
│ ├── problem_statement.md          # Detailed problem description
│ ├── theory.md                     # Heat transfer theory and equations
│ └── references.bib                # Academic references
├── visualization/
│ ├── plot_temperature.py           # Plot temperature profiles
│ ├── data_analytics.py             # Data analysis and post-processing
│ └── test_visualization.py         # Visualization tests
└── requirements.txt                # Python dependencies
```


## System Requirements

- **Operating System:** Windows 10/11 (64-bit)
- **Python:** 3.12.x (required - module is built for Python 3.12)
- **Compiler:** MSVC 2019 or later (comes with Visual Studio)
- **Build Tools:** CMake 3.15+
- **Memory:** 4GB RAM minimum
- **Disk Space:** ~500MB for build artifacts

**Note for Linux/macOS users:** The current build system is Windows-specific. For Linux/macOS, you'll need to:
- Modify `build.bat` to a shell script
- Adjust CMake paths for Unix systems
- Ensure Python 3.12 development headers are installed

## Prerequisites

### Required Software

**Python 3.12** (required - module is built for Python 3.12)
python --version  # Must be 3.12.x**CMake 3.15 or later**
- Download from: https://cmake.org/download/
- Or install via: `winget install Kitware.CMake`

**Visual Studio 2019 or later** (with C++ build tools)
- Includes MSVC compiler
- Visual C++ Redistributables (usually installed with Visual Studio)

**Visual C++ Redistributables** (if not installed with Visual Studio)hell
winget install Microsoft.VCRedist.2015+.x64
# Or download from: https://aka.ms/vs/17/release/vc_redist.x64.exe### 

Python Packages
```
pip install -r requirements.txt
# or
pip install numpy matplotlib pandas scipy pybind11
```
**Verify Python Version:**
```
python --version  # Must be 3.12.x
```
**Note:** The C++ module (`thermal_analysis_py.pyd`) is compiled for Python 3.12. If you're using a different Python version, you'll need to rebuild the module (see Building section).

## Usage

### Quick Start

1. **Install Dependencies:**
   ```
   pip install -r requirements.txt

   ```
   2. **Build C++ Module (if not already built):**
   ```
   cd calculations/cpp
   .\build.bat
   ```
   3. **Run Analysis (Constant Properties):**
   ```python
   from calculations.python.thermal_analysis import ThermalAnalysis
   
   analyzer = ThermalAnalysis()
   result = analyzer.run_analysis(10e6, 300)  # 10 MW/m², 300°C
   print(f"Max temperature: {result.max_temperature:.2f}°C")
   ```

   4. **Run Analysis (Temperature-Dependent Properties):**
   ```python
   from calculations.python.thermal_analysis import ThermalAnalysis, MaterialLibrary
   
   # Load material from file
   library = MaterialLibrary()
   tungsten = library.load_from_json('tungsten_properties.json', 'tungsten')
   
   # Create analyzer with temperature-dependent properties
   analyzer = ThermalAnalysis(material=tungsten, use_temp_dependent=True)
   result = analyzer.run_analysis(10e6, 300)
   
   print(f"Max temperature: {result.max_temperature:.2f}°C")
   print(f"Iterations: {result.iterations}")
   print(f"Converged: {result.converged}")
   ```

   5. **Create Visualizations:**
   ```python
   cd calculations/python/test
   python test_comprehensive_temperature_dependency.py
   ```

   6. **Run Transient Analysis:**
   ```python
   cd calculations/python/test
   python test_transient_analysis.py
   ```

### Running the Analysis

**Command Line:**
```
python calculations/python/test_integration.py
```
**Jupyter Notebook:**
```python
from calculations.python.thermal_analysis import ThermalAnalysis, MaterialLibrary
import matplotlib.pyplot as plt

# Temperature-dependent analysis
library = MaterialLibrary()
tungsten = library.load_from_json('tungsten_properties.json', 'tungsten')
analyzer = ThermalAnalysis(material=tungsten, use_temp_dependent=True)
result = analyzer.run_analysis(10e6, 300)

# Plot results
plt.plot(result.temperature_profile)
plt.show()
```

**Temperature-Dependent Analysis:**
```python
from calculations.python.thermal_analysis import ThermalAnalysis, MaterialLibrary

# Method 1: Load from file
library = MaterialLibrary()
material = library.load_from_json('tungsten_properties.json', 'tungsten')
analyzer = ThermalAnalysis(material=material, use_temp_dependent=True)

# Method 2: Use static method
analyzer = ThermalAnalysis.create_from_material_file(
    'tungsten_properties.json',
    material_name='tungsten',
    use_temp_dependent=True
)

# Method 3: Create programmatically
import thermal_analysis_py
material = thermal_analysis_py.MaterialProperties.tungsten()
analyzer = ThermalAnalysis(material=material, use_temp_dependent=True)

result = analyzer.run_analysis(heat_flux=10e6, coolant_temp=300)
```

**Advanced Features:**
```python
# Enable convergence diagnostics
analyzer.analyzer.set_store_convergence_history(True)
analyzer.analyzer.set_adaptive_iteration(True)
analyzer.analyzer.set_max_iterations(30)
analyzer.analyzer.set_convergence_tolerance(1e-5)

result = analyzer.run_analysis(10e6, 300)

# Access convergence history
if result.convergence_history:
    print(f"Convergence history: {result.convergence_history}")
    print(f"Final error: {result.final_error:.2e}")

# Access material properties
k_300 = material.thermal_conductivity_celsius(300)  # W/m·K
k_1000 = material.thermal_conductivity_celsius(1000)

# Extended properties (Phase 4)
if material.has_specific_heat():
    cp = material.specific_heat_celsius(1000)  # J/kg·K

if material.has_density():
    rho = material.density_celsius(1000)  # kg/m³
    alpha = material.thermal_diffusivity_celsius(1000)  # m²/s
```

**Transient Thermal Analysis (Startup/Shutdown):**
```python
from calculations.python.thermal_analysis import ThermalAnalysis, MaterialLibrary

# Load material with extended properties (required for transient analysis)
library = MaterialLibrary()
tungsten = library.load_from_json('tungsten_properties.json', 'tungsten')
analyzer = ThermalAnalysis(material=tungsten, use_temp_dependent=True)

# Startup analysis: Heat flux ramps from 0 to 10 MW/m²
result_startup = analyzer.run_startup(
    initial_temp=300.0,      # Initial temperature (°C)
    heat_flux=10e6,          # Final heat flux (W/m²)
    coolant_temp=300.0,      # Coolant temperature (°C)
    total_time=100.0        # Simulation time (seconds)
)

# Shutdown analysis: Heat flux goes to zero, wall cools
result_shutdown = analyzer.run_shutdown(
    initial_temp=2450.0,     # Steady-state temperature (°C)
    coolant_temp=300.0,       # Coolant temperature (°C)
    total_time=200.0         # Simulation time (seconds)
)

# Custom transient analysis with time-varying boundary conditions
def heat_flux_profile(t):
    if t < 50:
        return 10e6 * (t / 50.0)  # Ramp up
    elif t < 150:
        return 10e6  # Steady operation
    else:
        return 10e6 * (1.0 - (t - 150) / 50.0)  # Ramp down

def coolant_temp_profile(t):
    return 300.0 + 50.0 * (1.0 - np.exp(-t / 20.0))  # Gradual warm-up

result_cycle = analyzer.run_transient_analysis(
    initial_temp=300.0,
    heat_flux_func=heat_flux_profile,
    coolant_temp_func=coolant_temp_profile,
    total_time=200.0
)

# Access results
print(f"Startup: Final temp = {result_startup.max_temperature_history[-1]:.1f}°C")
print(f"Shutdown: Final temp = {result_shutdown.max_temperature_history[-1]:.1f}°C")
print(f"Time points: {len(result_cycle.time_points)}")
```

## C++ Backend / Python Frontend Architecture

This experiment uses a hybrid architecture:
- **C++ Backend**: High-performance thermal calculations
- **Python Frontend**: Data visualization, analytics, and post-processing

### Building the C++ Module
**Windows:**
```
cd calculations/cpp

# Clean previous builds (optional)
Remove-Item -Recurse -Force build -ErrorAction SilentlyContinue

# Build the module
.\build.bat
```
**What the build script does:**
1. Verifies Python 3.12 is being used
2. Configures CMake with the correct Python executable
3. Downloads pybind11 automatically (via FetchContent)
4. Compiles the C++ module
5. Copies `thermal_analysis_py.pyd` and `python312.dll` to `calculations/python/`

**Build Output:**
- `calculations/python/thermal_analysis_py.pyd` - The compiled Python extension
- `calculations/python/python312.dll` - Python DLL (required for loading .pyd)

### Using the Module

**Basic Usage (Constant Properties):**

```python
from calculations.python.thermal_analysis import ThermalAnalysis

# Create analyzer with default parameters (tungsten)
analyzer = ThermalAnalysis(k=170.0, h=7000.0, thickness=0.01)

# Run analysis
result = analyzer.run_analysis(heat_flux=10e6, coolant_temp=300)  # 10 MW/m², 300°C

print(f"Max temperature: {result.max_temperature:.2f}°C")
print(f"Back surface temp: {result.back_surface_temp:.2f}°C")
print(f"Temperature drop: {result.temperature_drop:.2f}°C")
```

**Temperature-Dependent Usage:**

```python
from calculations.python.thermal_analysis import ThermalAnalysis, MaterialLibrary

# Load material with extended properties
library = MaterialLibrary()
tungsten = library.load_from_json('tungsten_properties.json', 'tungsten')

# Create analyzer with temperature-dependent properties
analyzer = ThermalAnalysis(material=tungsten, use_temp_dependent=True)

# Configure solver settings
analyzer.analyzer.set_store_convergence_history(True)
analyzer.analyzer.set_adaptive_iteration(True)

# Run analysis
result = analyzer.run_analysis(heat_flux=10e6, coolant_temp=300)

print(f"Max temperature: {result.max_temperature:.2f}°C")
print(f"Iterations: {result.iterations}")
print(f"Converged: {result.converged}")
print(f"Final error: {result.final_error:.2e}")

# Access material properties
print(f"k at 1000°C: {tungsten.thermal_conductivity_celsius(1000):.2f} W/m·K")
if tungsten.has_specific_heat():
    print(f"cp at 1000°C: {tungsten.specific_heat_celsius(1000):.2f} J/kg·K")
```

**Advanced Usage:**

```python
# Compute temperature profile
profile = analyzer.compute_profile(heat_flux=10e6, coolant_temp=300, n_points=100)

# Save results to CSV
analyzer.save_results(result, "results/analysis_output.csv")

# Get material properties
props = analyzer.get_properties()
print(props)
```

### Testing the Integration

**Run comprehensive test suite:**
```bash
cd calculations/python/test
python test_comprehensive_temperature_dependency.py
```

**Run individual phase tests:**
```bash
# Phase 1: Basic temperature-dependent properties
python test_temperature_dependent.py

# Phase 2: Enhanced solver diagnostics
python test_phase2_diagnostics.py

# Phase 3: Material loading from files
python test_phase3_material_loading.py

# Phase 4: Extended properties (cp, rho)
python test_phase4_extended_properties.py
```

### Example Output

**Constant Properties:**
```
=== Fusion Reactor First Wall Thermal Analysis ===
Heat Flux: 10.0 MW/m²
Wall Thickness: 1.0 cm
Thermal Conductivity: 170 W/m·K (constant)
Heat Transfer Coefficient: 7000 W/m²·K
Coolant Temperature: 300°C

Results:
Temperature drop across wall: 588.2°C
Back surface temperature: 1728.6°C
Maximum temperature (plasma-facing): 2316.8°C

WARNING: Maximum temperature exceeds typical tungsten operating limits (2000°C)
Consider: Enhanced cooling, thinner wall, or alternative materials
```

**Temperature-Dependent Properties:**
```
=== Fusion Reactor First Wall Thermal Analysis ===
Heat Flux: 10.0 MW/m²
Wall Thickness: 1.0 cm
Material: tungsten (temperature-dependent)
Heat Transfer Coefficient: 7000 W/m²·K
Coolant Temperature: 300°C

Results:
Temperature drop across wall: 723.3°C
Back surface temperature: 1728.6°C
Maximum temperature (plasma-facing): 2451.9°C
Iterations: 7
Converged: Yes
Final error: 3.45e-05

Material Properties:
  k at 300°C: 158.2 W/m·K
  k at 1000°C: 147.6 W/m·K
  k at 2000°C: 138.8 W/m·K
  cp at 1000°C: 155.2 J/kg·K
  ρ at 1000°C: 19250 kg/m³
```

## Troubleshooting

**Common Causes and Solutions:**

1. **Python Version Mismatch**
   - **Problem:** Module was built for Python 3.12, but you're using a different version
   - **Solution:**
     ```powershell
     python --version  # Verify it's 3.12.x
     # If not, rebuild with Python 3.12 or switch to Python 3.12
     ```

2. **Missing Python DLL**
   - **Problem:** `python312.dll` not found
   - **Solution:** Rebuild the module - the build script should copy the DLL automatically
     ```powershell
     cd calculations/cpp
     .\build.bat
     ```

3. **Missing Visual C++ Runtime**
   - **Problem:** Module requires Visual C++ Redistributables
   - **Solution:** Install Visual C++ Redistributables
     ```powershell
     winget install Microsoft.VCRedist.2015+.x64
     # Or download from: https://aka.ms/vs/17/release/vc_redist.x64.exe
     ```

4. **DLL Search Path Issues**
   - **Problem:** Windows can't find required DLLs
   - **Solution:** The `thermal_analysis.py` wrapper automatically adds necessary DLL directories. If issues persist:
     - Ensure `python312.dll` is in the same directory as `thermal_analysis_py.pyd`
     - Check that base Python installation's `DLLs` folder is accessible

### Build Issues

**CMake can't find Python 3.12:**
```powershell
# Explicitly specify Python executable
cd calculations/cpp/build
cmake .. -DPython_EXECUTABLE="C:\Path\To\Python312\python.exe"
```

**Module not found after build:**
- Check that the `.pyd` file was copied to `calculations/python/`
- Verify the build completed successfully
- Check `calculations/cpp/build/` for error messages

**Build script reports wrong Python version:**
- Ensure you're using Python 3.12: `python --version`
- If using a virtual environment, activate it before building
- If multiple Python versions are installed, use `py -3.12` to specify

### Verification Steps

If you encounter issues, run the diagnostic script:
```
cd calculations/python
python diagnose_import.py
```
This will check:
- Python version compatibility
- DLL file locations
- Visual C++ runtime availability
- Import capability

## Material Considerations

### Tungsten Properties
- **Melting point**: 3422°C
- **Recommended operating limit**: 1800-2000°C
- **Advantages**: High melting point, low sputtering, low tritium retention
- **Challenges**: Brittleness, recrystallization, neutron embrittlement

**Temperature-Dependent Behavior:**
- **Thermal Conductivity**: Decreases from ~170 W/m·K at 300°C to ~100 W/m·K at 2000°C
- **Specific Heat**: Increases from ~120 J/kg·K at 300°C to ~160 J/kg·K at 2000°C
- **Density**: Decreases slightly from ~19300 kg/m³ at 300°C to ~19200 kg/m³ at 2000°C (thermal expansion)

**Impact on Analysis:**
Using temperature-dependent properties typically results in:
- **Higher maximum temperatures** (5-15% increase) due to reduced thermal conductivity at high temperatures
- **Non-linear temperature profiles** through the wall
- **More accurate predictions** for extreme heat flux conditions

### Alternative Materials

The material library supports multiple materials:

- **Low-activation ferritic-martensitic steels** (`steel_properties.json`)
  - Lower thermal conductivity (~30 W/m·K)
  - Lower operating temperature limits (~600-800°C)
  - Better structural properties at lower temperatures

- **SiC/SiC composites** (`sic_composite_properties.json`)
  - Moderate thermal conductivity (~50 W/m·K)
  - Good radiation resistance
  - Low activation

- **Tungsten alloys** with improved ductility
  - Similar properties to pure tungsten
  - Better mechanical properties

### Material Selection Guidelines

1. **High heat flux (>8 MW/m²)**: Tungsten required for temperature resistance
2. **Moderate heat flux (4-8 MW/m²)**: Consider steel or composites
3. **Structural components**: Steel or composites preferred
4. **Temperature-dependent analysis**: Essential for accurate predictions above 1000°C

## Temperature Dependancy Implementation Phases

### Phase 1: Basic Temperature-Dependent Properties ✅
- Implemented polynomial-based thermal conductivity `k(T)`
- Iterative solver for temperature-dependent analysis
- Backward compatibility with constant properties

### Phase 2: Enhanced Solver ✅
- Improved convergence checking (absolute and relative error)
- Adaptive iteration near plasma surface
- Convergence history and diagnostics
- Configurable solver parameters

### Phase 3: Data Management ✅
- Material library system for loading from JSON files
- Support for multiple materials
- Temperature range validation
- Material metadata storage

### Phase 4: Extended Properties ✅
- Temperature-dependent specific heat capacity `cp(T)`
- Temperature-dependent density `ρ(T)`
- Thermal diffusivity calculation `α(T) = k(T) / [ρ(T) · cp(T)]`
- Complete material property framework

### Phase 5: Transient Thermal Analysis ✅
- Time-dependent heat equation solver: `ρcp · ∂T/∂t = k · ∂²T/∂x²`
- Explicit finite difference method with automatic time step calculation
- Startup analysis: Heat flux ramps from zero to operating value
- Shutdown analysis: Zero heat flux boundary with natural cooling
- Complete cycle modeling: Startup → Operation → Shutdown
- Blended boundary condition approach:
  - **Startup/Operation**: Heat flux boundary condition at plasma-facing surface
  - **Shutdown**: Zero gradient (insulated) boundary condition allowing natural cooling
- Temperature history tracking over time
- High-fidelity visualization capabilities

**Key Implementation Details:**
- Automatic time step calculation using CFL stability condition
- Temperature-dependent material properties (k, cp, ρ) during transient evolution
- Stable boundary conditions for both heating and cooling scenarios
- Support for time-varying heat flux and coolant temperature profiles

**Key Findings:**
- Startup: Wall temperature rises from initial (e.g., 300°C) to steady-state (e.g., ~2500°C) over ~100 seconds
- Shutdown: Wall cools from steady-state to near-coolant temperature over ~200 seconds
- Heating rates during startup: ~20-25°C/s (average)
- Cooling rates during shutdown: ~10-15°C/s (average)
- Temperature-dependent properties significantly affect transient response times

## Future Work

- [X] Implement temperature-dependent material properties
- [X] Add transient thermal analysis for startup/shutdown
- [ ] Include neutron damage modeling
- [ ] Optimize cooling channel design
- [ ] Perform uncertainty quantification
- [ ] Parametric analysis to assess alternative material selection (Likely End point for indy study) 
- [ ] Add 3D finite element analysis
- [ ] Support for Linux/macOS build systems

## Contributing

Contributions are welcome! Please see CONTRIBUTING.md for guidelines.

## References

1. ITER Physics Basis, Nuclear Fusion (2007)
2. Zinkle, S.J., & Snead, L.L. "Designing Radiation Resistance in Materials for Fusion Energy" Annual Review of Materials Research (2014)
3. Rieth, M., et al. "Recent progress in research on tungsten materials for nuclear fusion applications in Europe" Journal of Nuclear Materials (2013)

## License

MIT License - See LICENSE file for details

## Contact

For questions or collaboration opportunities, please open an issue or contact the repository maintainers.

---

**Disclaimer**: This analysis is for educational and research purposes. Actual fusion reactor design requires comprehensive multi-physics analysis, experimental validation, and adherence to nuclear safety standards.
```

```markdown
# Fusion Reactor First Wall Heat Flux and Material Selection

## Overview

This repository contains calculations and analysis for determining the maximum temperature in a tungsten first wall of a deuterium-tritium (D-T) fusion reactor under extreme heat flux conditions. The problem addresses one of the most critical engineering challenges in fusion energy: managing the extreme thermal and radiation environment at the plasma-facing components (PFCs).

This project uses a **C++ backend / Python frontend architecture** for high-performance thermal calculations with modern visualization and data analytics capabilities.

**✨ New Features:**
- **Temperature-Dependent Material Properties**: The analysis supports temperature-dependent material properties, including thermal conductivity, specific heat capacity, and density. This enables more accurate thermal analysis by accounting for how material properties change with temperature, which is critical for fusion reactor applications where temperature gradients can be extreme.
- **Transient Thermal Analysis**: Time-dependent analysis for reactor startup and shutdown scenarios, modeling the evolution of temperature profiles over time using explicit finite difference methods.

## Problem Description

### Scenario
A D-T fusion reactor operates at steady state with plasma generating significant heat flux onto the inner surface of the first wall. The first wall is constructed from tungsten tiles, which must withstand:
- High temperatures
- Intense neutron bombardment
- Localized peak heat flux of **10 MW/m²**
- Wall thickness: **1 cm** (0.01 m)

A coolant (e.g., pressurized helium) flows behind the first wall to extract heat.

### Objective
1. Determine the maximum temperature within the tungsten first wall
2. Assess if the temperature exceeds material limits
3. Consider long-term neutron-induced material degradation
4. Address remote maintenance requirements

## Key Engineering Challenges

### 1. Extreme Heat Flux
Plasma-facing components must handle heat loads significantly higher than conventional power plants, requiring:
- Advanced cooling systems
- Materials with high thermal conductivity
- Optimized heat transfer surfaces

### 2. Neutron Damage (Radiation Embrittlement)
High-energy neutrons cause:
- Atomic displacements
- Material embrittlement
- Swelling over time
- Reduced structural integrity and lifetime

### 3. Material Selection and Lifetime
Engineers must select materials (tungsten or low-activation alloys) that can survive these conditions for reasonable periods (months to years) to maintain economic viability.

### 4. Remote Handling
Due to radioactivity after neutron bombardment, all maintenance, inspection, and replacement must be performed by specialized robots, adding design complexity.

## Simplified Thermal Analysis

### Given Parameters

| Parameter | Symbol | Value | Units |
|-----------|--------|-------|-------|
| Peak heat flux | q" | 10 | MW/m² |
| Wall thickness | Δx | 1 | cm (0.01 m) |
| Thermal conductivity (tungsten) | k | 170 | W/m·K (constant) or k(T) (temperature-dependent) |
| Heat transfer coefficient | h | 7,000 | W/m²·K |
| Coolant temperature | T_coolant | (assumed) | °C or K |

### Temperature Calculations

#### Step 1: Temperature Drop Across the Wall

Using Fourier's law of heat conduction:

```
ΔT = (q" × Thickness) / k
```

Where:
- ΔT = temperature drop across the wall
- q" = heat flux (10 MW/m² = 10 × 10⁶ W/m²)
- Thickness = wall thickness (0.01 m)
- k = thermal conductivity (170 W/m·K)

#### Step 2: Back Surface Temperature (Coolant Interface)

Using Newton's Law of Cooling:

```
q" = h(T_wall_back - T_coolant)
```

Rearranging to solve for T_wall_back:

```
T_wall_back = T_coolant + (q" / h)
```

Where:
- h = heat transfer coefficient (7,000 W/m²·K)
- T_wall_back = temperature at the coolant-facing surface
- T_coolant = coolant temperature

#### Step 3: Maximum Temperature (Plasma-Facing Surface)

```
T_max = T_wall_back + ΔT
```

Or combining the equations:

```
T_max = T_coolant + (q" / h) + (q" × Thickness) / k
```

**Note:** The original analysis used constant material properties. The current implementation supports both constant and temperature-dependent properties for improved accuracy. When using temperature-dependent properties, the analysis employs an iterative solver to account for the non-linear relationship between temperature and material properties.

## Temperature-Dependent Material Properties

### Overview

Material properties in fusion reactors vary significantly with temperature. For example, tungsten's thermal conductivity decreases from ~170 W/m·K at 300°C to ~100 W/m·K at 2000°C. This temperature dependence significantly affects thermal analysis results, typically leading to 5-15% higher maximum temperatures compared to constant property analysis.

### Supported Properties

The implementation supports temperature-dependent:

1. **Thermal Conductivity** `k(T)` - Critical for heat conduction calculations
2. **Specific Heat Capacity** `cp(T)` - Important for transient analysis and thermal mass
3. **Density** `ρ(T)` - Accounts for thermal expansion effects
4. **Thermal Diffusivity** `α(T) = k(T) / [ρ(T) · cp(T)]` - Derived property for heat transfer analysis

### Property Representation

Material properties are represented as polynomial functions:
```
P(T) = a₀ + a₁T + a₂T² + a₃T³ + ...
```
where `T` is temperature in Kelvin.

### Material Library System

Materials can be loaded from JSON files with the following structure:

```json
{
    "material_name": {
        "name": "tungsten",
        "thermal_conductivity": {
            "type": "polynomial",
            "coefficients": [173.0, -0.032, 1.2e-5, -2.0e-9],
            "temperature_range": {
                "min": 300.0,
                "max": 2500.0,
                "unit": "Kelvin"
            }
        },
        "specific_heat": {
            "type": "polynomial",
            "coefficients": [120.0, 0.02, -5.0e-6, 1.0e-9]
        },
        "density": {
            "type": "polynomial",
            "coefficients": [19300.0, -0.5, 1.0e-4]
        }
    }
}
```

### Iterative Solver

For temperature-dependent properties, the analysis uses an iterative solver that:
- Starts with an initial temperature profile estimate
- Updates material properties based on local temperature
- Iterates until convergence (typically 5-10 iterations)
- Provides convergence diagnostics and history

**Convergence Criteria:**
- Relative error tolerance: 1e-4 (default)
- Maximum iterations: 20 (default)
- Adaptive iteration near plasma surface for improved accuracy

**Solver Features:**
- Enhanced convergence checking (absolute and relative error)
- Adaptive iteration in high-gradient regions
- Convergence history tracking
- Configurable solver parameters

## The Deeper Engineering Problem

This simplified calculation provides a first-order estimate, but the true challenge is far more complex:

### Real-World Complications
- **Thermal cycling**: Repeated heating and cooling during reactor operation
- **Radiation effects**: Neutron-induced changes to material properties
- **Complex geometry**: 3D heat transfer in non-uniform tile configurations
- **Hydrogen embrittlement**: Tritium and deuterium absorption
- **Massive forces**: Electromagnetic and mechanical stresses
- **Corrosive coolants**: Chemical compatibility issues

### Required Approach
Engineers must rely on:
- Multi-physics simulations combining thermal, structural, and radiation effects
- Data from smaller-scale experiments
- Conservative design margins
- Robust remote handling systems for frequent replacements

### Testing Limitations
No existing facility can fully replicate the combined, unprecedented conditions of a commercial fusion reactor, making this one of the greatest materials engineering challenges of our time.

## Repository Contents

```
.
├── README.md                       # This file
├── calculations/
│ ├── cpp/                          # C++ backend source code
│ │ ├── thermal_analysis.h          # Header file
│ │ ├── thermal_analysis.cpp        # Implementation
│ │ ├── material_properties.h       # Material properties class (Phase 1-4)
│ │ ├── material_properties.cpp     # Material properties implementation
│ │ ├── bindings.cpp                # Python bindings (pybind11)
│ │ ├── CMakeLists.txt              # CMake build configuration
│ │ ├── build.bat                   # Windows build script
│ │ └── build/                      # Build directory (generated, gitignored)
│ ├── python/                       # Python frontend
│ │ ├── thermal_analysis.py         # Python wrapper interface
│ │ ├── material_library.py         # Material library for loading from files (Phase 3)
│ │ ├── thermal_analysis_py.pyd     # Compiled C++ module (built)
│ │ ├── python312.dll               # Python DLL (copied during build)
│ │ ├── __init__.py
│ │ └── test/                       # Test scripts
│ │   ├── test_temperature_dependent.py      # Phase 1 test
│ │   ├── test_phase2_diagnostics.py          # Phase 2 test
│ │   ├── test_phase3_material_loading.py     # Phase 3 test
│ │   ├── test_phase4_extended_properties.py  # Phase 4 test
│ │   ├── test_comprehensive_temperature_dependency.py  # Comprehensive test
│ │   └── test_transient_analysis.py  # Transient analysis test (Phase 5)
│ └── results/                      # Output data and plots
├── data/
│ ├── input/                        # Input data files
│ │ └── materials/                  # Material property JSON files
│ │   ├── tungsten_properties.json  # Tungsten with extended properties
│ │   ├── steel_properties.json     # Steel materials
│ │   └── sic_composite_properties.json  # SiC composite
│ └── output/                       # Generated data files
├── docs/
│ ├── problem_statement.md          # Detailed problem description
│ ├── theory.md                     # Heat transfer theory and equations
│ └── references.bib                # Academic references
├── visualization/
│ ├── plot_temperature.py           # Plot temperature profiles
│ ├── data_analytics.py             # Data analysis and post-processing
│ └── test_visualization.py         # Visualization tests
└── requirements.txt                # Python dependencies
```


## System Requirements

- **Operating System:** Windows 10/11 (64-bit)
- **Python:** 3.12.x (required - module is built for Python 3.12)
- **Compiler:** MSVC 2019 or later (comes with Visual Studio)
- **Build Tools:** CMake 3.15+
- **Memory:** 4GB RAM minimum
- **Disk Space:** ~500MB for build artifacts

**Note for Linux/macOS users:** The current build system is Windows-specific. For Linux/macOS, you'll need to:
- Modify `build.bat` to a shell script
- Adjust CMake paths for Unix systems
- Ensure Python 3.12 development headers are installed

## Prerequisites

### Required Software

**Python 3.12** (required - module is built for Python 3.12)
python --version  # Must be 3.12.x**CMake 3.15 or later**
- Download from: https://cmake.org/download/
- Or install via: `winget install Kitware.CMake`

**Visual Studio 2019 or later** (with C++ build tools)
- Includes MSVC compiler
- Visual C++ Redistributables (usually installed with Visual Studio)

**Visual C++ Redistributables** (if not installed with Visual Studio)hell
winget install Microsoft.VCRedist.2015+.x64
# Or download from: https://aka.ms/vs/17/release/vc_redist.x64.exe### 

Python Packages
```
pip install -r requirements.txt
# or
pip install numpy matplotlib pandas scipy pybind11
```
**Verify Python Version:**
```
python --version  # Must be 3.12.x
```
**Note:** The C++ module (`thermal_analysis_py.pyd`) is compiled for Python 3.12. If you're using a different Python version, you'll need to rebuild the module (see Building section).

## Usage

### Quick Start

1. **Install Dependencies:**
   ```
   pip install -r requirements.txt

   ```
   2. **Build C++ Module (if not already built):**
   ```
   cd calculations/cpp
   .\build.bat
   ```
   3. **Run Analysis (Constant Properties):**
   ```python
   from calculations.python.thermal_analysis import ThermalAnalysis
   
   analyzer = ThermalAnalysis()
   result = analyzer.run_analysis(10e6, 300)  # 10 MW/m², 300°C
   print(f"Max temperature: {result.max_temperature:.2f}°C")
   ```

   4. **Run Analysis (Temperature-Dependent Properties):**
   ```python
   from calculations.python.thermal_analysis import ThermalAnalysis, MaterialLibrary
   
   # Load material from file
   library = MaterialLibrary()
   tungsten = library.load_from_json('tungsten_properties.json', 'tungsten')
   
   # Create analyzer with temperature-dependent properties
   analyzer = ThermalAnalysis(material=tungsten, use_temp_dependent=True)
   result = analyzer.run_analysis(10e6, 300)
   
   print(f"Max temperature: {result.max_temperature:.2f}°C")
   print(f"Iterations: {result.iterations}")
   print(f"Converged: {result.converged}")
   ```

   5. **Create Visualizations:**
   ```python
   cd calculations/python/test
   python test_comprehensive_temperature_dependency.py
   ```

   6. **Run Transient Analysis:**
   ```python
   cd calculations/python/test
   python test_transient_analysis.py
   ```

### Running the Analysis

**Command Line:**
```
python calculations/python/test_integration.py
```
**Jupyter Notebook:**
```python
from calculations.python.thermal_analysis import ThermalAnalysis, MaterialLibrary
import matplotlib.pyplot as plt

# Temperature-dependent analysis
library = MaterialLibrary()
tungsten = library.load_from_json('tungsten_properties.json', 'tungsten')
analyzer = ThermalAnalysis(material=tungsten, use_temp_dependent=True)
result = analyzer.run_analysis(10e6, 300)

# Plot results
plt.plot(result.temperature_profile)
plt.show()
```

**Temperature-Dependent Analysis:**
```python
from calculations.python.thermal_analysis import ThermalAnalysis, MaterialLibrary

# Method 1: Load from file
library = MaterialLibrary()
material = library.load_from_json('tungsten_properties.json', 'tungsten')
analyzer = ThermalAnalysis(material=material, use_temp_dependent=True)

# Method 2: Use static method
analyzer = ThermalAnalysis.create_from_material_file(
    'tungsten_properties.json',
    material_name='tungsten',
    use_temp_dependent=True
)

# Method 3: Create programmatically
import thermal_analysis_py
material = thermal_analysis_py.MaterialProperties.tungsten()
analyzer = ThermalAnalysis(material=material, use_temp_dependent=True)

result = analyzer.run_analysis(heat_flux=10e6, coolant_temp=300)
```

**Advanced Features:**
```python
# Enable convergence diagnostics
analyzer.analyzer.set_store_convergence_history(True)
analyzer.analyzer.set_adaptive_iteration(True)
analyzer.analyzer.set_max_iterations(30)
analyzer.analyzer.set_convergence_tolerance(1e-5)

result = analyzer.run_analysis(10e6, 300)

# Access convergence history
if result.convergence_history:
    print(f"Convergence history: {result.convergence_history}")
    print(f"Final error: {result.final_error:.2e}")

# Access material properties
k_300 = material.thermal_conductivity_celsius(300)  # W/m·K
k_1000 = material.thermal_conductivity_celsius(1000)

# Extended properties (Phase 4)
if material.has_specific_heat():
    cp = material.specific_heat_celsius(1000)  # J/kg·K

if material.has_density():
    rho = material.density_celsius(1000)  # kg/m³
    alpha = material.thermal_diffusivity_celsius(1000)  # m²/s
```

**Transient Thermal Analysis (Startup/Shutdown):**
```python
from calculations.python.thermal_analysis import ThermalAnalysis, MaterialLibrary

# Load material with extended properties (required for transient analysis)
library = MaterialLibrary()
tungsten = library.load_from_json('tungsten_properties.json', 'tungsten')
analyzer = ThermalAnalysis(material=tungsten, use_temp_dependent=True)

# Startup analysis: Heat flux ramps from 0 to 10 MW/m²
result_startup = analyzer.run_startup(
    initial_temp=300.0,      # Initial temperature (°C)
    heat_flux=10e6,          # Final heat flux (W/m²)
    coolant_temp=300.0,      # Coolant temperature (°C)
    total_time=100.0        # Simulation time (seconds)
)

# Shutdown analysis: Heat flux goes to zero, wall cools
result_shutdown = analyzer.run_shutdown(
    initial_temp=2450.0,     # Steady-state temperature (°C)
    coolant_temp=300.0,       # Coolant temperature (°C)
    total_time=200.0         # Simulation time (seconds)
)

# Custom transient analysis with time-varying boundary conditions
def heat_flux_profile(t):
    if t < 50:
        return 10e6 * (t / 50.0)  # Ramp up
    elif t < 150:
        return 10e6  # Steady operation
    else:
        return 10e6 * (1.0 - (t - 150) / 50.0)  # Ramp down

def coolant_temp_profile(t):
    return 300.0 + 50.0 * (1.0 - np.exp(-t / 20.0))  # Gradual warm-up

result_cycle = analyzer.run_transient_analysis(
    initial_temp=300.0,
    heat_flux_func=heat_flux_profile,
    coolant_temp_func=coolant_temp_profile,
    total_time=200.0
)

# Access results
print(f"Startup: Final temp = {result_startup.max_temperature_history[-1]:.1f}°C")
print(f"Shutdown: Final temp = {result_shutdown.max_temperature_history[-1]:.1f}°C")
print(f"Time points: {len(result_cycle.time_points)}")
```

## C++ Backend / Python Frontend Architecture

This experiment uses a hybrid architecture:
- **C++ Backend**: High-performance thermal calculations
- **Python Frontend**: Data visualization, analytics, and post-processing

### Building the C++ Module
**Windows:**
```
cd calculations/cpp

# Clean previous builds (optional)
Remove-Item -Recurse -Force build -ErrorAction SilentlyContinue

# Build the module
.\build.bat
```
**What the build script does:**
1. Verifies Python 3.12 is being used
2. Configures CMake with the correct Python executable
3. Downloads pybind11 automatically (via FetchContent)
4. Compiles the C++ module
5. Copies `thermal_analysis_py.pyd` and `python312.dll` to `calculations/python/`

**Build Output:**
- `calculations/python/thermal_analysis_py.pyd` - The compiled Python extension
- `calculations/python/python312.dll` - Python DLL (required for loading .pyd)

### Using the Module

**Basic Usage (Constant Properties):**

```python
from calculations.python.thermal_analysis import ThermalAnalysis

# Create analyzer with default parameters (tungsten)
analyzer = ThermalAnalysis(k=170.0, h=7000.0, thickness=0.01)

# Run analysis
result = analyzer.run_analysis(heat_flux=10e6, coolant_temp=300)  # 10 MW/m², 300°C

print(f"Max temperature: {result.max_temperature:.2f}°C")
print(f"Back surface temp: {result.back_surface_temp:.2f}°C")
print(f"Temperature drop: {result.temperature_drop:.2f}°C")
```

**Temperature-Dependent Usage:**

```python
from calculations.python.thermal_analysis import ThermalAnalysis, MaterialLibrary

# Load material with extended properties
library = MaterialLibrary()
tungsten = library.load_from_json('tungsten_properties.json', 'tungsten')

# Create analyzer with temperature-dependent properties
analyzer = ThermalAnalysis(material=tungsten, use_temp_dependent=True)

# Configure solver settings
analyzer.analyzer.set_store_convergence_history(True)
analyzer.analyzer.set_adaptive_iteration(True)

# Run analysis
result = analyzer.run_analysis(heat_flux=10e6, coolant_temp=300)

print(f"Max temperature: {result.max_temperature:.2f}°C")
print(f"Iterations: {result.iterations}")
print(f"Converged: {result.converged}")
print(f"Final error: {result.final_error:.2e}")

# Access material properties
print(f"k at 1000°C: {tungsten.thermal_conductivity_celsius(1000):.2f} W/m·K")
if tungsten.has_specific_heat():
    print(f"cp at 1000°C: {tungsten.specific_heat_celsius(1000):.2f} J/kg·K")
```

**Advanced Usage:**

```python
# Compute temperature profile
profile = analyzer.compute_profile(heat_flux=10e6, coolant_temp=300, n_points=100)

# Save results to CSV
analyzer.save_results(result, "results/analysis_output.csv")

# Get material properties
props = analyzer.get_properties()
print(props)
```

### Testing the Integration

**Run comprehensive test suite:**
```bash
cd calculations/python/test
python test_comprehensive_temperature_dependency.py
```

**Run individual phase tests:**
```bash
# Phase 1: Basic temperature-dependent properties
python test_temperature_dependent.py

# Phase 2: Enhanced solver diagnostics
python test_phase2_diagnostics.py

# Phase 3: Material loading from files
python test_phase3_material_loading.py

# Phase 4: Extended properties (cp, rho)
python test_phase4_extended_properties.py

# Phase 5: Transient analysis (startup/shutdown)
python test_transient_analysis.py
```

### Example Output

**Constant Properties:**
```
=== Fusion Reactor First Wall Thermal Analysis ===
Heat Flux: 10.0 MW/m²
Wall Thickness: 1.0 cm
Thermal Conductivity: 170 W/m·K (constant)
Heat Transfer Coefficient: 7000 W/m²·K
Coolant Temperature: 300°C

Results:
Temperature drop across wall: 588.2°C
Back surface temperature: 1728.6°C
Maximum temperature (plasma-facing): 2316.8°C

WARNING: Maximum temperature exceeds typical tungsten operating limits (2000°C)
Consider: Enhanced cooling, thinner wall, or alternative materials
```

**Temperature-Dependent Properties:**
```
=== Fusion Reactor First Wall Thermal Analysis ===
Heat Flux: 10.0 MW/m²
Wall Thickness: 1.0 cm
Material: tungsten (temperature-dependent)
Heat Transfer Coefficient: 7000 W/m²·K
Coolant Temperature: 300°C

Results:
Temperature drop across wall: 723.3°C
Back surface temperature: 1728.6°C
Maximum temperature (plasma-facing): 2451.9°C
Iterations: 7
Converged: Yes
Final error: 3.45e-05

Material Properties:
  k at 300°C: 158.2 W/m·K
  k at 1000°C: 147.6 W/m·K
  k at 2000°C: 138.8 W/m·K
  cp at 1000°C: 155.2 J/kg·K
  ρ at 1000°C: 19250 kg/m³
```

## Troubleshooting

**Common Causes and Solutions:**

1. **Python Version Mismatch**
   - **Problem:** Module was built for Python 3.12, but you're using a different version
   - **Solution:**
     ```powershell
     python --version  # Verify it's 3.12.x
     # If not, rebuild with Python 3.12 or switch to Python 3.12
     ```

2. **Missing Python DLL**
   - **Problem:** `python312.dll` not found
   - **Solution:** Rebuild the module - the build script should copy the DLL automatically
     ```powershell
     cd calculations/cpp
     .\build.bat
     ```

3. **Missing Visual C++ Runtime**
   - **Problem:** Module requires Visual C++ Redistributables
   - **Solution:** Install Visual C++ Redistributables
     ```powershell
     winget install Microsoft.VCRedist.2015+.x64
     # Or download from: https://aka.ms/vs/17/release/vc_redist.x64.exe
     ```

4. **DLL Search Path Issues**
   - **Problem:** Windows can't find required DLLs
   - **Solution:** The `thermal_analysis.py` wrapper automatically adds necessary DLL directories. If issues persist:
     - Ensure `python312.dll` is in the same directory as `thermal_analysis_py.pyd`
     - Check that base Python installation's `DLLs` folder is accessible

### Build Issues

**CMake can't find Python 3.12:**
```powershell
# Explicitly specify Python executable
cd calculations/cpp/build
cmake .. -DPython_EXECUTABLE="C:\Path\To\Python312\python.exe"
```

**Module not found after build:**
- Check that the `.pyd` file was copied to `calculations/python/`
- Verify the build completed successfully
- Check `calculations/cpp/build/` for error messages

**Build script reports wrong Python version:**
- Ensure you're using Python 3.12: `python --version`
- If using a virtual environment, activate it before building
- If multiple Python versions are installed, use `py -3.12` to specify

### Verification Steps

If you encounter issues, run the diagnostic script:
```
cd calculations/python
python diagnose_import.py
```
This will check:
- Python version compatibility
- DLL file locations
- Visual C++ runtime availability
- Import capability

## Material Considerations

### Tungsten Properties
- **Melting point**: 3422°C
- **Recommended operating limit**: 1800-2000°C
- **Advantages**: High melting point, low sputtering, low tritium retention
- **Challenges**: Brittleness, recrystallization, neutron embrittlement

**Temperature-Dependent Behavior:**
- **Thermal Conductivity**: Decreases from ~170 W/m·K at 300°C to ~100 W/m·K at 2000°C
- **Specific Heat**: Increases from ~120 J/kg·K at 300°C to ~160 J/kg·K at 2000°C
- **Density**: Decreases slightly from ~19300 kg/m³ at 300°C to ~19200 kg/m³ at 2000°C (thermal expansion)

**Impact on Analysis:**
Using temperature-dependent properties typically results in:
- **Higher maximum temperatures** (5-15% increase) due to reduced thermal conductivity at high temperatures
- **Non-linear temperature profiles** through the wall
- **More accurate predictions** for extreme heat flux conditions

### Alternative Materials

The material library supports multiple materials:

- **Low-activation ferritic-martensitic steels** (`steel_properties.json`)
  - Lower thermal conductivity (~30 W/m·K)
  - Lower operating temperature limits (~600-800°C)
  - Better structural properties at lower temperatures

- **SiC/SiC composites** (`sic_composite_properties.json`)
  - Moderate thermal conductivity (~50 W/m·K)
  - Good radiation resistance
  - Low activation

- **Tungsten alloys** with improved ductility
  - Similar properties to pure tungsten
  - Better mechanical properties

### Material Selection Guidelines

1. **High heat flux (>8 MW/m²)**: Tungsten required for temperature resistance
2. **Moderate heat flux (4-8 MW/m²)**: Consider steel or composites
3. **Structural components**: Steel or composites preferred
4. **Temperature-dependent analysis**: Essential for accurate predictions above 1000°C

## Temperature Dependancy Implementation Phases

### Phase 1: Basic Temperature-Dependent Properties ✅
- Implemented polynomial-based thermal conductivity `k(T)`
- Iterative solver for temperature-dependent analysis
- Backward compatibility with constant properties

### Phase 2: Enhanced Solver ✅
- Improved convergence checking (absolute and relative error)
- Adaptive iteration near plasma surface
- Convergence history and diagnostics
- Configurable solver parameters

### Phase 3: Data Management ✅
- Material library system for loading from JSON files
- Support for multiple materials
- Temperature range validation
- Material metadata storage

### Phase 4: Extended Properties ✅
- Temperature-dependent specific heat capacity `cp(T)`
- Temperature-dependent density `ρ(T)`
- Thermal diffusivity calculation `α(T) = k(T) / [ρ(T) · cp(T)]`
- Complete material property framework

### Phase 5: Transient Thermal Analysis ✅
- Time-dependent heat equation solver: `ρcp · ∂T/∂t = k · ∂²T/∂x²`
- Explicit finite difference method with automatic time step calculation
- Startup analysis: Heat flux ramps from zero to operating value
- Shutdown analysis: Zero heat flux boundary with natural cooling
- Complete cycle modeling: Startup → Operation → Shutdown
- Blended boundary condition approach:
  - **Startup/Operation**: Heat flux boundary condition at plasma-facing surface
  - **Shutdown**: Zero gradient (insulated) boundary condition allowing natural cooling
- Temperature history tracking over time
- High-fidelity visualization capabilities

**Key Implementation Details:**
- Automatic time step calculation using CFL stability condition
- Temperature-dependent material properties (k, cp, ρ) during transient evolution
- Stable boundary conditions for both heating and cooling scenarios
- Support for time-varying heat flux and coolant temperature profiles

**Key Findings:**
- Startup: Wall temperature rises from initial (e.g., 300°C) to steady-state (e.g., ~2500°C) over ~100 seconds
- Shutdown: Wall cools from steady-state to near-coolant temperature over ~200 seconds
- Heating rates during startup: ~20-25°C/s (average)
- Cooling rates during shutdown: ~10-15°C/s (average)
- Temperature-dependent properties significantly affect transient response times

## Future Work

- [X] Implement temperature-dependent material properties
- [X] Add transient thermal analysis for startup/shutdown
- [ ] Include neutron damage modeling
- [ ] Optimize cooling channel design
- [ ] Perform uncertainty quantification
- [ ] Parametric analysis to assess alternative material selection (Likely End point for indy study) 
- [ ] Add 3D finite element analysis
- [ ] Support for Linux/macOS build systems

## Contributing

Contributions are welcome! Please see CONTRIBUTING.md for guidelines.

## References

1. ITER Physics Basis, Nuclear Fusion (2007)
2. Zinkle, S.J., & Snead, L.L. "Designing Radiation Resistance in Materials for Fusion Energy" Annual Review of Materials Research (2014)
3. Rieth, M., et al. "Recent progress in research on tungsten materials for nuclear fusion applications in Europe" Journal of Nuclear Materials (2013)

## License

MIT License - See LICENSE file for details

## Contact

For questions or collaboration opportunities, please open an issue or contact the repository maintainers.

---

**Disclaimer**: This analysis is for educational and research purposes. Actual fusion reactor design requires comprehensive multi-physics analysis, experimental validation, and adherence to nuclear safety standards.
```

```markdown
# Fusion Reactor First Wall Heat Flux and Material Selection

## Overview

This repository contains calculations and analysis for determining the maximum temperature in a tungsten first wall of a deuterium-tritium (D-T) fusion reactor under extreme heat flux conditions. The problem addresses one of the most critical engineering challenges in fusion energy: managing the extreme thermal and radiation environment at the plasma-facing components (PFCs).

This project uses a **C++ backend / Python frontend architecture** for high-performance thermal calculations with modern visualization and data analytics capabilities.

**✨ New Features:**
- **Temperature-Dependent Material Properties**: The analysis supports temperature-dependent material properties, including thermal conductivity, specific heat capacity, and density. This enables more accurate thermal analysis by accounting for how material properties change with temperature, which is critical for fusion reactor applications where temperature gradients can be extreme.
- **Transient Thermal Analysis**: Time-dependent analysis for reactor startup and shutdown scenarios, modeling the evolution of temperature profiles over time using explicit finite difference methods.

## Problem Description

### Scenario
A D-T fusion reactor operates at steady state with plasma generating significant heat flux onto the inner surface of the first wall. The first wall is constructed from tungsten tiles, which must withstand:
- High temperatures
- Intense neutron bombardment
- Localized peak heat flux of **10 MW/m²**
- Wall thickness: **1 cm** (0.01 m)

A coolant (e.g., pressurized helium) flows behind the first wall to extract heat.

### Objective
1. Determine the maximum temperature within the tungsten first wall
2. Assess if the temperature exceeds material limits
3. Consider long-term neutron-induced material degradation
4. Address remote maintenance requirements

## Key Engineering Challenges

### 1. Extreme Heat Flux
Plasma-facing components must handle heat loads significantly higher than conventional power plants, requiring:
- Advanced cooling systems
- Materials with high thermal conductivity
- Optimized heat transfer surfaces

### 2. Neutron Damage (Radiation Embrittlement)
High-energy neutrons cause:
- Atomic displacements
- Material embrittlement
- Swelling over time
- Reduced structural integrity and lifetime

### 3. Material Selection and Lifetime
Engineers must select materials (tungsten or low-activation alloys) that can survive these conditions for reasonable periods (months to years) to maintain economic viability.

### 4. Remote Handling
Due to radioactivity after neutron bombardment, all maintenance, inspection, and replacement must be performed by specialized robots, adding design complexity.

## Simplified Thermal Analysis

### Given Parameters

| Parameter | Symbol | Value | Units |
|-----------|--------|-------|-------|
| Peak heat flux | q" | 10 | MW/m² |
| Wall thickness | Δx | 1 | cm (0.01 m) |
| Thermal conductivity (tungsten) | k | 170 | W/m·K (constant) or k(T) (temperature-dependent) |
| Heat transfer coefficient | h | 7,000 | W/m²·K |
| Coolant temperature | T_coolant | (assumed) | °C or K |

### Temperature Calculations

#### Step 1: Temperature Drop Across the Wall

Using Fourier's law of heat conduction:

```
ΔT = (q" × Thickness) / k
```

Where:
- ΔT = temperature drop across the wall
- q" = heat flux (10 MW/m² = 10 × 10⁶ W/m²)
- Thickness = wall thickness (0.01 m)
- k = thermal conductivity (170 W/m·K)

#### Step 2: Back Surface Temperature (Coolant Interface)

Using Newton's Law of Cooling:

```
q" = h(T_wall_back - T_coolant)
```

Rearranging to solve for T_wall_back:

```
T_wall_back = T_coolant + (q" / h)
```

Where:
- h = heat transfer coefficient (7,000 W/m²·K)
- T_wall_back = temperature at the coolant-facing surface
- T_coolant = coolant temperature

#### Step 3: Maximum Temperature (Plasma-Facing Surface)

```
T_max = T_wall_back + ΔT
```

Or combining the equations:

```
T_max = T_coolant + (q" / h) + (q" × Thickness) / k
```

**Note:** The original analysis used constant material properties. The current implementation supports both constant and temperature-dependent properties for improved accuracy. When using temperature-dependent properties, the analysis employs an iterative solver to account for the non-linear relationship between temperature and material properties.

## Temperature-Dependent Material Properties

### Overview

Material properties in fusion reactors vary significantly with temperature. For example, tungsten's thermal conductivity decreases from ~170 W/m·K at 300°C to ~100 W/m·K at 2000°C. This temperature dependence significantly affects thermal analysis results, typically leading to 5-15% higher maximum temperatures compared to constant property analysis.

### Supported Properties

The implementation supports temperature-dependent:

1. **Thermal Conductivity** `k(T)` - Critical for heat conduction calculations
2. **Specific Heat Capacity** `cp(T)` - Important for transient analysis and thermal mass
3. **Density** `ρ(T)` - Accounts for thermal expansion effects
4. **Thermal Diffusivity** `α(T) = k(T) / [ρ(T) · cp(T)]` - Derived property for heat transfer analysis

### Property Representation

Material properties are represented as polynomial functions:
```
P(T) = a₀ + a₁T + a₂T² + a₃T³ + ...
```
where `T` is temperature in Kelvin.

### Material Library System

Materials can be loaded from JSON files with the following structure:

```json
{
    "material_name": {
        "name": "tungsten",
        "thermal_conductivity": {
            "type": "polynomial",
            "coefficients": [173.0, -0.032, 1.2e-5, -2.0e-9],
            "temperature_range": {
                "min": 300.0,
                "max": 2500.0,
                "unit": "Kelvin"
            }
        },
        "specific_heat": {
            "type": "polynomial",
            "coefficients": [120.0, 0.02, -5.0e-6, 1.0e-9]
        },
        "density": {
            "type": "polynomial",
            "coefficients": [19300.0, -0.5, 1.0e-4]
        }
    }
}
```

### Iterative Solver

For temperature-dependent properties, the analysis uses an iterative solver that:
- Starts with an initial temperature profile estimate
- Updates material properties based on local temperature
- Iterates until convergence (typically 5-10 iterations)
- Provides convergence diagnostics and history

**Convergence Criteria:**
- Relative error tolerance: 1e-4 (default)
- Maximum iterations: 20 (default)
- Adaptive iteration near plasma surface for improved accuracy

**Solver Features:**
- Enhanced convergence checking (absolute and relative error)
- Adaptive iteration in high-gradient regions
- Convergence history tracking
- Configurable solver parameters

## The Deeper Engineering Problem

This simplified calculation provides a first-order estimate, but the true challenge is far more complex:

### Real-World Complications
- **Thermal cycling**: Repeated heating and cooling during reactor operation
- **Radiation effects**: Neutron-induced changes to material properties
- **Complex geometry**: 3D heat transfer in non-uniform tile configurations
- **Hydrogen embrittlement**: Tritium and deuterium absorption
- **Massive forces**: Electromagnetic and mechanical stresses
- **Corrosive coolants**: Chemical compatibility issues

### Required Approach
Engineers must rely on:
- Multi-physics simulations combining thermal, structural, and radiation effects
- Data from smaller-scale experiments
- Conservative design margins
- Robust remote handling systems for frequent replacements

### Testing Limitations
No existing facility can fully replicate the combined, unprecedented conditions of a commercial fusion reactor, making this one of the greatest materials engineering challenges of our time.

## Repository Contents

```
.
├── README.md                       # This file
├── calculations/
│ ├── cpp/                          # C++ backend source code
│ │ ├── thermal_analysis.h          # Header file
│ │ ├── thermal_analysis.cpp        # Implementation
│ │ ├── material_properties.h       # Material properties class (Phase 1-4)
│ │ ├── material_properties.cpp     # Material properties implementation
│ │ ├── bindings.cpp                # Python bindings (pybind11)
│ │ ├── CMakeLists.txt              # CMake build configuration
│ │ ├── build.bat                   # Windows build script
│ │ └── build/                      # Build directory (generated, gitignored)
│ ├── python/                       # Python frontend
│ │ ├── thermal_analysis.py         # Python wrapper interface
│ │ ├── material_library.py         # Material library for loading from files (Phase 3)
│ │ ├── thermal_analysis_py.pyd     # Compiled C++ module (built)
│ │ ├── python312.dll               # Python DLL (copied during build)
│ │ ├── __init__.py
│ │ └── test/                       # Test scripts
│ │   ├── test_temperature_dependent.py      # Phase 1 test
│ │   ├── test_phase2_diagnostics.py          # Phase 2 test
│ │   ├── test_phase3_material_loading.py     # Phase 3 test
│ │   ├── test_phase4_extended_properties.py  # Phase 4 test
│ │   ├── test_comprehensive_temperature_dependency.py  # Comprehensive test
│ │   └── test_transient_analysis.py  # Transient analysis test (Phase 5)
│ └── results/                      # Output data and plots
├── data/
│ ├── input/                        # Input data files
│ │ └── materials/                  # Material property JSON files
│ │   ├── tungsten_properties.json  # Tungsten with extended properties
│ │   ├── steel_properties.json     # Steel materials
│ │   └── sic_composite_properties.json  # SiC composite
│ └── output/                       # Generated data files
├── docs/
│ ├── problem_statement.md          # Detailed problem description
│ ├── theory.md                     # Heat transfer theory and equations
│ └── references.bib                # Academic references
├── visualization/
│ ├── plot_temperature.py           # Plot temperature profiles
│ ├── data_analytics.py             # Data analysis and post-processing
│ └── test_visualization.py         # Visualization tests
└── requirements.txt                # Python dependencies
```


## System Requirements

- **Operating System:** Windows 10/11 (64-bit)
- **Python:** 3.12.x (required - module is built for Python 3.12)
- **Compiler:** MSVC 2019 or later (comes with Visual Studio)
- **Build Tools:** CMake 3.15+
- **Memory:** 4GB RAM minimum
- **Disk Space:** ~500MB for build artifacts

**Note for Linux/macOS users:** The current build system is Windows-specific. For Linux/macOS, you'll need to:
- Modify `build.bat` to a shell script
- Adjust CMake paths for Unix systems
- Ensure Python 3.12 development headers are installed

## Prerequisites

### Required Software

**Python 3.12** (required - module is built for Python 3.12)
python --version  # Must be 3.12.x**CMake 3.15 or later**
- Download from: https://cmake.org/download/
- Or install via: `winget install Kitware.CMake`

**Visual Studio 2019 or later** (with C++ build tools)
- Includes MSVC compiler
- Visual C++ Redistributables (usually installed with Visual Studio)

**Visual C++ Redistributables** (if not installed with Visual Studio)hell
winget install Microsoft.VCRedist.2015+.x64
# Or download from: https://aka.ms/vs/17/release/vc_redist.x64.exe### 

Python Packages
```
pip install -r requirements.txt
# or
pip install numpy matplotlib pandas scipy pybind11
```
**Verify Python Version:**
```
python --version  # Must be 3.12.x
```
**Note:** The C++ module (`thermal_analysis_py.pyd`) is compiled for Python 3.12. If you're using a different Python version, you'll need to rebuild the module (see Building section).

## Usage

### Quick Start

1. **Install Dependencies:**
   ```
   pip install -r requirements.txt

   ```
   2. **Build C++ Module (if not already built):**
   ```
   cd calculations/cpp
   .\build.bat
   ```
   3. **Run Analysis (Constant Properties):**
   ```python
   from calculations.python.thermal_analysis import ThermalAnalysis
   
   analyzer = ThermalAnalysis()
   result = analyzer.run_analysis(10e6, 300)  # 10 MW/m², 300°C
   print(f"Max temperature: {result.max_temperature:.2f}°C")
   ```

   4. **Run Analysis (Temperature-Dependent Properties):**
   ```python
   from calculations.python.thermal_analysis import ThermalAnalysis, MaterialLibrary
   
   # Load material from file
   library = MaterialLibrary()
   tungsten = library.load_from_json('tungsten_properties.json', 'tungsten')
   
   # Create analyzer with temperature-dependent properties
   analyzer = ThermalAnalysis(material=tungsten, use_temp_dependent=True)
   result = analyzer.run_analysis(10e6, 300)
   
   print(f"Max temperature: {result.max_temperature:.2f}°C")
   print(f"Iterations: {result.iterations}")
   print(f"Converged: {result.converged}")
   ```

   5. **Create Visualizations:**
   ```python
   cd calculations/python/test
   python test_comprehensive_temperature_dependency.py
   ```

   6. **Run Transient Analysis:**
   ```python
   cd calculations/python/test
   python test_transient_analysis.py
   ```

### Running the Analysis

**Command Line:**
```
python calculations/python/test_integration.py
```
**Jupyter Notebook:**
```python
from calculations.python.thermal_analysis import ThermalAnalysis, MaterialLibrary
import matplotlib.pyplot as plt

# Temperature-dependent analysis
library = MaterialLibrary()
tungsten = library.load_from_json('tungsten_properties.json', 'tungsten')
analyzer = ThermalAnalysis(material=tungsten, use_temp_dependent=True)
result = analyzer.run_analysis(10e6, 300)

# Plot results
plt.plot(result.temperature_profile)
plt.show()
```

**Temperature-Dependent Analysis:**
```python
from calculations.python.thermal_analysis import ThermalAnalysis, MaterialLibrary

# Method 1: Load from file
library = MaterialLibrary()
material = library.load_from_json('tungsten_properties.json', 'tungsten')
analyzer = ThermalAnalysis(material=material, use_temp_dependent=True)

# Method 2: Use static method
analyzer = ThermalAnalysis.create_from_material_file(
    'tungsten_properties.json',
    material_name='tungsten',
    use_temp_dependent=True
)

# Method 3: Create programmatically
import thermal_analysis_py
material = thermal_analysis_py.MaterialProperties.tungsten()
analyzer = ThermalAnalysis(material=material, use_temp_dependent=True)

result = analyzer.run_analysis(heat_flux=10e6, coolant_temp=300)
```

**Advanced Features:**
```python
# Enable convergence diagnostics
analyzer.analyzer.set_store_convergence_history(True)
analyzer.analyzer.set_adaptive_iteration(True)
analyzer.analyzer.set_max_iterations(30)
analyzer.analyzer.set_convergence_tolerance(1e-5)

result = analyzer.run_analysis(10e6, 300)

# Access convergence history
if result.convergence_history:
    print(f"Convergence history: {result.convergence_history}")
    print(f"Final error: {result.final_error:.2e}")

# Access material properties
k_300 = material.thermal_conductivity_celsius(300)  # W/m·K
k_1000 = material.thermal_conductivity_celsius(1000)

# Extended properties (Phase 4)
if material.has_specific_heat():
    cp = material.specific_heat_celsius(1000)  # J/kg·K

if material.has_density():
    rho = material.density_celsius(1000)  # kg/m³
    alpha = material.thermal_diffusivity_celsius(1000)  # m²/s
```

**Transient Thermal Analysis (Startup/Shutdown):**
```python
from calculations.python.thermal_analysis import ThermalAnalysis, MaterialLibrary

# Load material with extended properties (required for transient analysis)
library = MaterialLibrary()
tungsten = library.load_from_json('tungsten_properties.json', 'tungsten')
analyzer = ThermalAnalysis(material=tungsten, use_temp_dependent=True)

# Startup analysis: Heat flux ramps from 0 to 10 MW/m²
result_startup = analyzer.run_startup(
    initial_temp=300.0,      # Initial temperature (°C)
    heat_flux=10e6,          # Final heat flux (W/m²)
    coolant_temp=300.0,      # Coolant temperature (°C)
    total_time=100.0        # Simulation time (seconds)
)

# Shutdown analysis: Heat flux goes to zero, wall cools
result_shutdown = analyzer.run_shutdown(
    initial_temp=2450.0,     # Steady-state temperature (°C)
    coolant_temp=300.0,       # Coolant temperature (°C)
    total_time=200.0         # Simulation time (seconds)
)

# Custom transient analysis with time-varying boundary conditions
def heat_flux_profile(t):
    if t < 50:
        return 10e6 * (t / 50.0)  # Ramp up
    elif t < 150:
        return 10e6  # Steady operation
    else:
        return 10e6 * (1.0 - (t - 150) / 50.0)  # Ramp down

def coolant_temp_profile(t):
    return 300.0 + 50.0 * (1.0 - np.exp(-t / 20.0))  # Gradual warm-up

result_cycle = analyzer.run_transient_analysis(
    initial_temp=300.0,
    heat_flux_func=heat_flux_profile,
    coolant_temp_func=coolant_temp_profile,
    total_time=200.0
)

# Access results
print(f"Startup: Final temp = {result_startup.max_temperature_history[-1]:.1f}°C")
print(f"Shutdown: Final temp = {result_shutdown.max_temperature_history[-1]:.1f}°C")
print(f"Time points: {len(result_cycle.time_points)}")
```

## C++ Backend / Python Frontend Architecture

This experiment uses a hybrid architecture:
- **C++ Backend**: High-performance thermal calculations
- **Python Frontend**: Data visualization, analytics, and post-processing

### Building the C++ Module
**Windows:**
```
cd calculations/cpp

# Clean previous builds (optional)
Remove-Item -Recurse -Force build -ErrorAction SilentlyContinue

# Build the module
.\build.bat
```
**What the build script does:**
1. Verifies Python 3.12 is being used
2. Configures CMake with the correct Python executable
3. Downloads pybind11 automatically (via FetchContent)
4. Compiles the C++ module
5. Copies `thermal_analysis_py.pyd` and `python312.dll` to `calculations/python/`

**Build Output:**
- `calculations/python/thermal_analysis_py.pyd` - The compiled Python extension
- `calculations/python/python312.dll` - Python DLL (required for loading .pyd)

### Using the Module

**Basic Usage (Constant Properties):**

```python
from calculations.python.thermal_analysis import ThermalAnalysis

# Create analyzer with default parameters (tungsten)
analyzer = ThermalAnalysis(k=170.0, h=7000.0, thickness=0.01)

# Run analysis
result = analyzer.run_analysis(heat_flux=10e6, coolant_temp=300)  # 10 MW/m², 300°C

print(f"Max temperature: {result.max_temperature:.2f}°C")
print(f"Back surface temp: {result.back_surface_temp:.2f}°C")
print(f"Temperature drop: {result.temperature_drop:.2f}°C")
```

**Temperature-Dependent Usage:**

```python
from calculations.python.thermal_analysis import ThermalAnalysis, MaterialLibrary

# Load material with extended properties
library = MaterialLibrary()
tungsten = library.load_from_json('tungsten_properties.json', 'tungsten')

# Create analyzer with temperature-dependent properties
analyzer = ThermalAnalysis(material=tungsten, use_temp_dependent=True)

# Configure solver settings
analyzer.analyzer.set_store_convergence_history(True)
analyzer.analyzer.set_adaptive_iteration(True)

# Run analysis
result = analyzer.run_analysis(heat_flux=10e6, coolant_temp=300)

print(f"Max temperature: {result.max_temperature:.2f}°C")
print(f"Iterations: {result.iterations}")
print(f"Converged: {result.converged}")
print(f"Final error: {result.final_error:.2e}")

# Access material properties
print(f"k at 1000°C: {tungsten.thermal_conductivity_celsius(1000):.2f} W/m·K")
if tungsten.has_specific_heat():
    print(f"cp at 1000°C: {tungsten.specific_heat_celsius(1000):.2f} J/kg·K")
```

**Advanced Usage:**

```python
# Compute temperature profile
profile = analyzer.compute_profile(heat_flux=10e6, coolant_temp=300, n_points=100)

# Save results to CSV
analyzer.save_results(result, "results/analysis_output.csv")

# Get material properties
props = analyzer.get_properties()
print(props)
```

### Testing the Integration

**Run comprehensive test suite:**
```bash
cd calculations/python/test
python test_comprehensive_temperature_dependency.py
```

**Run individual phase tests:**
```bash
# Phase 1: Basic temperature-dependent properties
python test_temperature_dependent.py

# Phase 2: Enhanced solver diagnostics
python test_phase2_diagnostics.py

# Phase 3: Material loading from files
python test_phase3_material_loading.py

# Phase 4: Extended properties (cp, rho)
python test_phase4_extended_properties.py

# Phase 5: Transient analysis (startup/shutdown)
python test_transient_analysis.py
```

### Example Output

**Constant Properties:**
```
=== Fusion Reactor First Wall Thermal Analysis ===
Heat Flux: 10.0 MW/m²
Wall Thickness: 1.0 cm
Thermal Conductivity: 170 W/m·K (constant)
Heat Transfer Coefficient: 7000 W/m²·K
Coolant Temperature: 300°C

Results:
Temperature drop across wall: 588.2°C
Back surface temperature: 1728.6°C
Maximum temperature (plasma-facing): 2316.8°C

WARNING: Maximum temperature exceeds typical tungsten operating limits (2000°C)
Consider: Enhanced cooling, thinner wall, or alternative materials
```

**Temperature-Dependent Properties:**
```
=== Fusion Reactor First Wall Thermal Analysis ===
Heat Flux: 10.0 MW/m²
Wall Thickness: 1.0 cm
Material: tungsten (temperature-dependent)
Heat Transfer Coefficient: 7000 W/m²·K
Coolant Temperature: 300°C

Results:
Temperature drop across wall: 723.3°C
Back surface temperature: 1728.6°C
Maximum temperature (plasma-facing): 2451.9°C
Iterations: 7
Converged: Yes
Final error: 3.45e-05

Material Properties:
  k at 300°C: 158.2 W/m·K
  k at 1000°C: 147.6 W/m·K
  k at 2000°C: 138.8 W/m·K
  cp at 1000°C: 155.2 J/kg·K
  ρ at 1000°C: 19250 kg/m³
```

**Transient Analysis (Startup):**
```
=== Transient Thermal Analysis: Startup ===
Initial Temperature: 300.0°C
Final Heat Flux: 10.0 MW/m²
Coolant Temperature: 300.0°C
Simulation Time: 100.0 seconds

Results:
Final max temperature: 2500.4°C
Final back surface temp: 1769.1°C
Time steps: ~100,000
Average heating rate: ~22°C/s
```

**Transient Analysis (Shutdown):**
```
=== Transient Thermal Analysis: Shutdown ===
Initial Temperature: 2451.9°C (steady-state)
Coolant Temperature: 300.0°C
Simulation Time: 200.0 seconds

Results:
Final max temperature: ~300-400°C (near coolant)
Temperature drop: ~2100°C
Time steps: ~100,000
Average cooling rate: ~10-12°C/s
```

## Troubleshooting

**Common Causes and Solutions:**

1. **Python Version Mismatch**
   - **Problem:** Module was built for Python 3.12, but you're using a different version
   - **Solution:**
     ```powershell
     python --version  # Verify it's 3.12.x
     # If not, rebuild with Python 3.12 or switch to Python 3.12
     ```

2. **Missing Python DLL**
   - **Problem:** `python312.dll` not found
   - **Solution:** Rebuild the module - the build script should copy the DLL automatically
     ```powershell
     cd calculations/cpp
     .\build.bat
     ```

3. **Missing Visual C++ Runtime**
   - **Problem:** Module requires Visual C++ Redistributables
   - **Solution:** Install Visual C++ Redistributables
     ```powershell
     winget install Microsoft.VCRedist.2015+.x64
     # Or download from: https://aka.ms/vs/17/release/vc_redist.x64.exe
     ```

4. **DLL Search Path Issues**
   - **Problem:** Windows can't find required DLLs
   - **Solution:** The `thermal_analysis.py` wrapper automatically adds necessary DLL directories. If issues persist:
     - Ensure `python312.dll` is in the same directory as `thermal_analysis_py.pyd`
     - Check that base Python installation's `DLLs` folder is accessible

### Build Issues

**CMake can't find Python 3.12:**
```powershell
# Explicitly specify Python executable
cd calculations/cpp/build
cmake .. -DPython_EXECUTABLE="C:\Path\To\Python312\python.exe"
```

**Module not found after build:**
- Check that the `.pyd` file was copied to `calculations/python/`
- Verify the build completed successfully
- Check `calculations/cpp/build/` for error messages

**Build script reports wrong Python version:**
- Ensure you're using Python 3.12: `python --version`
- If using a virtual environment, activate it before building
- If multiple Python versions are installed, use `py -3.12` to specify

### Verification Steps

If you encounter issues, run the diagnostic script:
```
cd calculations/python
python diagnose_import.py
```
This will check:
- Python version compatibility
- DLL file locations
- Visual C++ runtime availability
- Import capability

## Material Considerations

### Tungsten Properties
- **Melting point**: 3422°C
- **Recommended operating limit**: 1800-2000°C
- **Advantages**: High melting point, low sputtering, low tritium retention
- **Challenges**: Brittleness, recrystallization, neutron embrittlement

**Temperature-Dependent Behavior:**
- **Thermal Conductivity**: Decreases from ~170 W/m·K at 300°C to ~100 W/m·K at 2000°C
- **Specific Heat**: Increases from ~120 J/kg·K at 300°C to ~160 J/kg·K at 2000°C
- **Density**: Decreases slightly from ~19300 kg/m³ at 300°C to ~19200 kg/m³ at 2000°C (thermal expansion)

**Impact on Analysis:**
Using temperature-dependent properties typically results in:
- **Higher maximum temperatures** (5-15% increase) due to reduced thermal conductivity at high temperatures
- **Non-linear temperature profiles** through the wall
- **More accurate predictions** for extreme heat flux conditions

### Alternative Materials

The material library supports multiple materials:

- **Low-activation ferritic-martensitic steels** (`steel_properties.json`)
  - Lower thermal conductivity (~30 W/m·K)
  - Lower operating temperature limits (~600-800°C)
  - Better structural properties at lower temperatures

- **SiC/SiC composites** (`sic_composite_properties.json`)
  - Moderate thermal conductivity (~50 W/m·K)
  - Good radiation resistance
  - Low activation

- **Tungsten alloys** with improved ductility
  - Similar properties to pure tungsten
  - Better mechanical properties

### Material Selection Guidelines

1. **High heat flux (>8 MW/m²)**: Tungsten required for temperature resistance
2. **Moderate heat flux (4-8 MW/m²)**: Consider steel or composites
3. **Structural components**: Steel or composites preferred
4. **Temperature-dependent analysis**: Essential for accurate predictions above 1000°C

## Temperature Dependancy Implementation Phases

### Phase 1: Basic Temperature-Dependent Properties ✅
- Implemented polynomial-based thermal conductivity `k(T)`
- Iterative solver for temperature-dependent analysis
- Backward compatibility with constant properties

### Phase 2: Enhanced Solver ✅
- Improved convergence checking (absolute and relative error)
- Adaptive iteration near plasma surface
- Convergence history and diagnostics
- Configurable solver parameters

### Phase 3: Data Management ✅
- Material library system for loading from JSON files
- Support for multiple materials
- Temperature range validation
- Material metadata storage

### Phase 4: Extended Properties ✅
- Temperature-dependent specific heat capacity `cp(T)`
- Temperature-dependent density `ρ(T)`
- Thermal diffusivity calculation `α(T) = k(T) / [ρ(T) · cp(T)]`
- Complete material property framework

### Phase 5: Transient Thermal Analysis ✅
- Time-dependent heat equation solver: `ρcp · ∂T/∂t = k · ∂²T/∂x²`
- Explicit finite difference method with automatic time step calculation
- Startup analysis: Heat flux ramps from zero to operating value
- Shutdown analysis: Zero heat flux boundary with natural cooling
- Complete cycle modeling: Startup → Operation → Shutdown
- Blended boundary condition approach:
  - **Startup/Operation**: Heat flux boundary condition at plasma-facing surface
  - **Shutdown**: Zero gradient (insulated) boundary condition allowing natural cooling
- Temperature history tracking over time
- High-fidelity visualization capabilities

**Key Implementation Details:**
- Automatic time step calculation using CFL stability condition
- Temperature-dependent material properties (k, cp, ρ) during transient evolution
- Stable boundary conditions for both heating and cooling scenarios
- Support for time-varying heat flux and coolant temperature profiles

**Key Findings:**
- Startup: Wall temperature rises from initial (e.g., 300°C) to steady-state (e.g., ~2500°C) over ~100 seconds
- Shutdown: Wall cools from steady-state to near-coolant temperature over ~200 seconds
- Heating rates during startup: ~20-25°C/s (average)
- Cooling rates during shutdown: ~10-15°C/s (average)
- Temperature-dependent properties significantly affect transient response times

## Future Work

- [X] Implement temperature-dependent material properties
- [X] Add transient thermal analysis for startup/shutdown
- [ ] Include neutron damage modeling
- [ ] Optimize cooling channel design
- [ ] Perform uncertainty quantification
- [ ] Parametric analysis to assess alternative material selection (Likely End point for indy study) 
- [ ] Add 3D finite element analysis
- [ ] Support for Linux/macOS build systems

## Contributing

Contributions are welcome! Please see CONTRIBUTING.md for guidelines.

## References

1. ITER Physics Basis, Nuclear Fusion (2007)
2. Zinkle, S.J., & Snead, L.L. "Designing Radiation Resistance in Materials for Fusion Energy" Annual Review of Materials Research (2014)
3. Rieth, M., et al. "Recent progress in research on tungsten materials for nuclear fusion applications in Europe" Journal of Nuclear Materials (2013)

## License

MIT License - See LICENSE file for details

## Contact

For questions or collaboration opportunities, please open an issue or contact the repository maintainers.

---

**Disclaimer**: This analysis is for educational and research purposes. Actual fusion reactor design requires comprehensive multi-physics analysis, experimental validation, and adherence to nuclear safety standards.
```


Checking for linting issues:



Updated the README with transient thermal analysis documentation. Summary of changes:

## Updates Made:

1. **New Features Section**: Added transient thermal analysis alongside temperature-dependent properties.

2. **Phase 5 Documentation**: Added a section covering:
   - Time-dependent heat equation solver
   - Explicit finite difference method
   - Startup and shutdown analysis
   - Blended boundary condition approach (heat flux for startup, zero gradient for shutdown)
   - Implementation details and key findings

3. **Usage Examples**: Added code examples for:
   - Startup analysis
   - Shutdown analysis
   - Custom transient analysis with time-varying boundary conditions

4. **Example Output**: Added example outputs showing typical startup and shutdown results.

5. **Future Work**: Marked transient thermal analysis as complete.

6. **Test Files**: Added `test_transient_analysis.py` to the repository structure.

The README now documents the transient thermal analysis feature, including the blended boundary condition approach that enables accurate startup and shutdown modeling.

