# Fusion Reactor First Wall Heat Flux and Material Selection

## Overview

This repository contains calculations and analysis for determining the maximum temperature in a tungsten first wall of a deuterium-tritium (D-T) fusion reactor under extreme heat flux conditions. The problem addresses one of the most critical engineering challenges in fusion energy: managing the extreme thermal and radiation environment at the plasma-facing components (PFCs).

This project uses a **C++ backend / Python frontend architecture** for high-performance thermal calculations with modern visualization and data analytics capabilities.

**✨ New Features:**
- **Temperature-Dependent Material Properties**: The analysis supports temperature-dependent material properties, including thermal conductivity, specific heat capacity, and density. This enables more accurate thermal analysis by accounting for how material properties change with temperature, which is critical for fusion reactor applications where temperature gradients can be extreme.
- **Transient Thermal Analysis**: Time-dependent analysis for reactor startup and shutdown scenarios, modeling the evolution of temperature profiles over time using explicit finite difference methods.
- **Neutron Damage Modeling**: Comprehensive radiation damage modeling including displacement per atom (DPA) accumulation, thermal conductivity degradation, material swelling, embrittlement, and lifetime predictions. Validated against fusion reactor literature and integrated with thermal analysis for combined effects.
- **Cooling Channel Optimization**: Advanced cooling channel design optimization system that minimizes wall temperature while respecting engineering constraints (pressure drop, pumping power, coolant temperature rise). Supports multiple coolants (helium, water, liquid metal), calculates convective heat transfer coefficients, and performs comprehensive parametric sweeps with high-fidelity visualization.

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
│ │ ├── neutron_damage.h            # Neutron damage model header (Phase 6)
│ │ ├── neutron_damage.cpp          # Neutron damage model implementation (Phase 6)
│ │ ├── coolant_properties.h        # Coolant properties class (cooling optimization)
│ │ ├── coolant_properties.cpp      # Coolant properties implementation
│ │ ├── cooling_channel.h           # Cooling channel analysis class
│ │ └── cooling_channel.cpp         # Cooling channel analysis implementation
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
│ │   ├── test_transient_analysis.py  # Transient analysis test (Phase 5)
│ │   ├── test_neutron_damage.py  # Neutron damage modeling test (Phase 6)
│ │   ├── test_cooling_optimization.py  # Cooling channel optimization test
│ │   └── test_kabuki_case.py  # Comprehensive material selection study (Kabuki test case)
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

   7. **Run Neutron Damage Analysis:**
   ```python
   cd calculations/python/test
   python test_neutron_damage.py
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

# Phase 6: Neutron damage modeling
python test_neutron_damage.py

# Cooling channel optimization
python test_cooling_optimization.py

# Comprehensive material selection study (Kabuki test case)
python test_kabuki_case.py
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
Final max temperature: 300.1°C (near coolant)
Temperature drop: 2151.8°C
Time steps: ~100,000
Average cooling rate: ~2100°C/s
```

**Neutron Damage Analysis:**
```
=== Neutron Damage Modeling ===
Neutron flux: 1.00e+18 n/m²·s
Exposure time: 1.00 years

Results:
DPA: 5.05
Thermal conductivity reduction: 0.777 (22.3% reduction)
Swelling strain: 0.25%
Embrittlement factor: 0.859
Lifetime exceeded: False
Material lifetime: 3.96 years

Literature Validation:
  ✓ DPA rate: 5.05/year is within typical range (5-15 DPA/year)
  ✓ Thermal conductivity: 22.3% reduction at 5 DPA is reasonable
  ✓ Swelling: 0.25% at 5 DPA is typical for tungsten
  ✓ Lifetime: 3.96 years to 20 DPA aligns with design targets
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

### Phase 6: Neutron Damage Modeling ✅
- Displacement per atom (DPA) accumulation based on NRT model
- Thermal conductivity degradation with exponential decay model
- Material swelling and embrittlement tracking
- Lifetime predictions based on neutron flux
- Material-specific damage models (tungsten, steel)
- Integration with thermal analysis for combined effects
- Comprehensive visualization and analysis tools

**Key Implementation Details:**
- DPA calculation: `DPA = flux × time × efficiency × scaling_factor`
- Thermal conductivity: `k(dpa) = k₀ × exp(-degradation_rate × dpa)` with 50% floor
- Swelling: Linear model with 2% cap for tungsten
- Embrittlement: Exponential model with 30% floor
- Lifetime prediction: Time to reach maximum DPA based on flux-dependent DPA rate

**Key Findings:**
- DPA rate: 5.05 DPA/year at 1e18 n/m²·s (validated against literature: 5-15 DPA/year)
- Thermal conductivity: 22.3% reduction at 5 DPA (literature: 20-50% over 10-30 DPA)
- Swelling: 0.25% at 5 DPA (typical for tungsten: <1% in service)
- Material lifetime: 3.96 years to 20 DPA at 1e18 n/m²·s (aligns with design targets: 1-5 years)
- Tungsten shows superior radiation resistance vs steel for high-flux applications

## Neutron Damage Modeling

### Overview

Neutron damage modeling accounts for radiation-induced material degradation in fusion reactor first walls. High-energy neutrons (14.1 MeV average from D-T fusion) cause:

- **Atomic displacements** - Measured in Displacement per Atom (DPA)
- **Thermal conductivity degradation** - Reduced heat transfer capability
- **Material swelling** - Volumetric expansion
- **Embrittlement** - Reduced ductility and fracture toughness

### Model Parameters

The damage model uses material-specific parameters based on fusion reactor literature:

- **Displacement threshold** (eV) - Energy required to displace an atom
- **Damage efficiency** - Fraction of displacements that cause permanent damage
- **Thermal conductivity degradation rate** - Reduction per DPA
- **Swelling rate** - Volumetric expansion per DPA
- **Embrittlement rate** - Ductility loss per DPA
- **Maximum DPA lifetime** - DPA limit before material failure

### Usage

**Basic Damage Calculation:**
```python
from calculations.python.thermal_analysis import NeutronDamageModel

# Create damage model for tungsten
model = NeutronDamageModel.tungsten()

# Calculate damage for 1 year exposure
neutron_flux = 1.0e18  # n/m²·s (typical fusion reactor)
exposure_time = 365.25 * 24 * 3600  # 1 year in seconds

result = model.calculate_damage(neutron_flux, exposure_time)
print(f"DPA: {result.dpa:.4f}")
print(f"Thermal conductivity reduction: {result.thermal_conductivity_reduction:.3f}")
print(f"Swelling: {result.swelling_strain*100:.2f}%")
print(f"Embrittlement factor: {result.embrittlement_factor:.3f}")
```

**Damage History Over Time:**
```python
# Calculate damage accumulation over 10 years
history = model.calculate_damage_history(neutron_flux, 10.0 * 365.25 * 24 * 3600, time_steps=200)

# Access results at each time step
for damage_result in history:
    print(f"Time: {damage_result.exposure_time/(365.25*24*3600):.2f} years, "
          f"DPA: {damage_result.dpa:.2f}, k/k₀: {damage_result.thermal_conductivity_reduction:.3f}")
```

**Lifetime Prediction:**
```python
# Predict material lifetime based on neutron flux
lifetime_seconds = model.predict_lifetime(neutron_flux)
lifetime_years = lifetime_seconds / (365.25 * 24 * 3600)
print(f"Predicted lifetime: {lifetime_years:.2f} years")
```

**Material Comparison:**
```python
# Compare tungsten vs steel
model_tungsten = NeutronDamageModel.tungsten()
model_steel = NeutronDamageModel.steel()

damage_tungsten = model_tungsten.calculate_damage(neutron_flux, exposure_time)
damage_steel = model_steel.calculate_damage(neutron_flux, exposure_time)

print(f"Tungsten lifetime: {model_tungsten.predict_lifetime(neutron_flux)/(365.25*24*3600):.2f} years")
print(f"Steel lifetime: {model_steel.predict_lifetime(neutron_flux)/(365.25*24*3600):.2f} years")
```

### Integration with Thermal Analysis

Neutron damage affects material properties over time, requiring:
1. Calculate damage accumulation based on neutron flux and exposure time
2. Modify material properties (especially thermal conductivity)
3. Re-run thermal analysis with degraded properties
4. Track temperature evolution as damage accumulates

This enables lifetime predictions and maintenance scheduling for fusion reactor components.

**Example: Combined Thermal + Damage Analysis:**
```python
from calculations.python.thermal_analysis import ThermalAnalysis, MaterialLibrary, NeutronDamageModel

# Load material and create analyzers
library = MaterialLibrary()
tungsten = library.load_from_json('tungsten_properties.json', 'tungsten')
analyzer = ThermalAnalysis(material=tungsten, use_temp_dependent=True)
damage_model = NeutronDamageModel.tungsten()

# Initial thermal analysis (no damage)
result_initial = analyzer.run_analysis(heat_flux=10e6, coolant_temp=300)
print(f"Initial max temperature: {result_initial.max_temperature:.2f}°C")

# Calculate damage after 1 year
neutron_flux = 1.0e18  # n/m²·s
exposure_time = 365.25 * 24 * 3600  # 1 year
damage_result = damage_model.calculate_damage(neutron_flux, exposure_time)

print(f"After 1 year exposure:")
print(f"  DPA: {damage_result.dpa:.2f}")
print(f"  Thermal conductivity reduction: {damage_result.thermal_conductivity_reduction:.3f}")

# Note: Full implementation would modify MaterialProperties object
# to account for degraded thermal conductivity in subsequent thermal analyses
```

### Model Validation

The neutron damage model has been validated against fusion reactor literature:

- **DPA Rate**: 5.05 DPA/year at 1e18 n/m²·s is within typical range (5-15 DPA/year)
- **Thermal Conductivity**: 22.3% reduction at 5 DPA aligns with literature (20-50% reduction over 10-30 DPA)
- **Swelling**: 0.25% at 5 DPA is typical for tungsten (<1% swelling in service conditions)
- **Lifetime**: 3.96 years to 20 DPA aligns with fusion reactor design targets (1-5 years typical)

### Material-Specific Models

The implementation includes pre-configured models for:

- **Tungsten**: Optimized for high-temperature, high-flux applications
  - Max DPA lifetime: 20 DPA
  - Moderate thermal conductivity degradation
  - Low swelling rate
  - Superior radiation resistance

- **Steel**: For structural components and lower-temperature applications
  - Max DPA lifetime: 3 DPA
  - Higher thermal conductivity degradation
  - Higher swelling rate
  - Lower radiation resistance than tungsten

### Key Findings
## Uncertainty Quantification (UQ)

### Overview

We quantified how uncertainties in loading and design parameters propagate to wall temperatures using Monte Carlo simulation and Sobol global sensitivity analysis. The model uses temperature-dependent material properties and the same C++ backend as the deterministic analyses.

### Uncertainty Model

- Heat flux: truncated normal, mean 10 MW/m², σ = 7.5% of mean
- Heat transfer coefficient h: truncated normal, mean 11 kW/m²·K, σ = 15% of mean, truncated to 8–18 kW/m²·K (literature-feasible for He at ~8 MPa)
- Wall thickness: truncated normal around 1.0 cm, σ = 3% of mean, truncated to 0.95–1.05× (manufacturing tolerance)
- Coolant temperature: normal, mean 300°C, σ = 5% of mean

### Summary Results (10 MW/m², tungsten, He cooling)

With literature-feasible uncertainty distributions (h mean = 11 kW/m²·K, thickness ±5% manufacturing tolerance):

- **Mean maximum temperature**: ≈ 2196°C
- **Standard deviation**: ≈ 156°C
- **95% confidence interval**: ≈ 1938–2452°C
- **P(Tmax > 2000°C)**: ≈ 89.3%
- **P(Tmax > 2500°C)**: ≈ 2.4%

**Key Findings:**
- The probabilistic mean (2196°C) aligns closely with the deterministic result using mean parameters (h=11 kW/m²·K), confirming proper uncertainty propagation
- The reduced probability of exceeding 2500°C (2.4% vs 42.9% with lower h) reflects the improved cooling capability at higher heat transfer coefficients
- Even with improved cooling (h=11 kW/m²·K), mean temperatures remain above the recommended tungsten operating limit (1800–2000°C) for steady operation
- Achieving ≤~2000°C steady operation at 10 MW/m² typically requires h ≥12–15 kW/m²·K and/or thinner effective conduction paths (e.g., thinner armor with near-channel cooling or impinging jet cooling)

**Sensitivity Analysis:**
Global sensitivity analysis (Sobol indices) identifies the most influential parameters:
- Heat flux and heat transfer coefficient are the dominant factors (first-order indices >0.3)
- Wall thickness has moderate influence
- Coolant temperature has minimal direct effect but contributes through interactions

### Usage

**Basic UQ Analysis:**

```python
from calculations.python.uncertainty_quantification import UncertaintyQuantification

# Initialize UQ framework
uq = UncertaintyQuantification(
    material_file='tungsten_properties.json',
    material_name='tungsten',
    use_temp_dependent=True
)

# Set default uncertainty distributions (literature-feasible)
uq.set_default_uncertainties(
    heat_flux_mean=10e6,      # 10 MW/m²
    heat_flux_std_pct=7.5,    # 7.5% uncertainty
    h_mean=11000.0,           # 11 kW/m²·K
    h_std_pct=15.0            # 15% uncertainty
)

# Run Monte Carlo simulation
results = uq.monte_carlo_simulation(n_samples=1000)

# Compute statistics
stats = uq.compute_statistics()

# Print summary
uq.print_summary()

# Create visualizations
uq.plot_uncertainty_propagation(output_dir='results/')
```

**Sobol Sensitivity Analysis:**

```python
# Run global sensitivity analysis
sobol_results = uq.sobol_sensitivity_analysis(n_samples=512)

# Access sensitivity indices
print("First-order indices:", sobol_results['S1'])
print("Total-effect indices:", sobol_results['ST'])
```

**Running the UQ Analysis:**

```bash
cd calculations/python/test
python test_uncertainty_quantification.py
```

### Figure

Comprehensive UQ visualization (inputs, output distributions, CDF, sensitivity):

![Uncertainty Quantification](calculations/results/uncertainty_quantification.png)


- Neutron damage significantly reduces thermal conductivity over time, leading to higher operating temperatures
- Tungsten shows superior radiation resistance compared to steel for high-flux fusion applications
- Material lifetime is inversely proportional to neutron flux (logarithmic relationship)
- Combined thermal + damage analysis reveals critical temperature increases that could affect reactor safety

## Cooling Channel Optimization

### Overview

The cooling channel optimization system enables automated design of cooling channels for fusion reactor first walls. The system optimizes channel geometry (diameter, spacing) and flow conditions (velocity) to minimize wall temperature while respecting engineering constraints.

### Key Features

- **Multi-Coolant Support**: Temperature-dependent properties for helium, water, and liquid metal coolants
- **Flow Analysis**: Calculates Reynolds number, Nusselt number, friction factor, and convective heat transfer coefficient
- **Pressure Drop & Pumping Power**: Computes pressure drop and pumping power requirements
- **Coolant Temperature Rise**: Calculates coolant temperature rise based on heat removal
- **Constrained Optimization**: Uses `scipy.optimize` (SLSQP method) to find optimal designs within constraints
- **Parametric Sweeps**: Comprehensive design space exploration
- **Literature Validation**: Compares results against established fusion reactor engineering literature
- **High-Fidelity Visualization**: 12-panel comprehensive plots with contour maps, trade-off analysis, and design space feasibility

### Supported Coolants

- **Helium**: Pressurized helium (8 MPa) for high-temperature applications
- **Water**: Pressurized water for moderate temperature applications
- **Liquid Metal**: High-performance liquid metal coolants

### Flow Regime Analysis

The system automatically determines flow regime (laminar/turbulent) and uses appropriate correlations:
- **Laminar Flow** (Re < 2300): Sieder-Tate correlation
- **Turbulent Flow** (Re ≥ 2300): Dittus-Boelter correlation
- **Friction Factor**: Swamee-Jain approximation for turbulent flow, analytical solution for laminar

### Usage

**Basic Optimization:**
```python
from calculations.python.test.test_cooling_optimization import optimize_cooling_channel

# Optimize cooling channel design
opt_result, opt_channel, opt_analysis = optimize_cooling_channel(
    heat_flux=10e6,              # 10 MW/m²
    coolant_temp=300.0,          # 300°C
    max_pressure_drop=2e6,       # 2 MPa
    max_pumping_power=500e3,     # 500 kW
    max_dT_coolant=500.0         # 500 K max temperature rise
)

print(f"Optimal diameter: {opt_result.x[0]*1000:.2f} mm")
print(f"Optimal spacing: {opt_result.x[1]*1000:.2f} mm")
print(f"Optimal velocity: {opt_result.x[2]:.2f} m/s")
print(f"Max temperature: {opt_result.fun:.2f}°C")
```

**Direct Channel Analysis:**
```python
import thermal_analysis_py

# Create coolant
coolant = thermal_analysis_py.CoolantProperties.helium()

# Create cooling channel
channel = thermal_analysis_py.CoolingChannel(
    diameter=0.007,      # 7 mm
    spacing=0.01,         # 10 mm
    length=0.5,           # 50 cm
    coolant=coolant,
    num_channels=1
)
channel.set_flow_velocity(50.0)  # 50 m/s

# Analyze
analysis = channel.analyze(coolant_temp=300.0, heat_flux=10e6)

print(f"Heat transfer coefficient: {analysis.heat_transfer_coefficient/1000:.2f} kW/m²·K")
print(f"Reynolds number: {analysis.reynolds_number:.0f}")
print(f"Pressure drop: {analysis.pressure_drop/1e6:.3f} MPa")
print(f"Pumping power: {analysis.pumping_power/1e3:.2f} kW")
print(f"Coolant temp rise: {analysis.coolant_temperature_rise:.1f} K")
```

**Comprehensive Analysis:**
```python
cd calculations/python/test
python test_cooling_optimization.py
```

This runs:
1. Optimization to find optimal channel design
2. Parametric sweep across design space
3. Literature validation
4. High-fidelity 12-panel visualization

### Optimization Constraints

The optimizer minimizes maximum wall temperature subject to:
- **Pressure Drop**: ΔP < max_pressure_drop (typically 0.1-2.0 MPa)
- **Pumping Power**: P_pump < max_pumping_power (typically 100-500 kW)
- **Coolant Temperature Rise**: ΔT_coolant < max_dT_coolant (typically 200-500 K for extreme heat flux)

### Literature Validation

Results are validated against fusion reactor engineering literature:
- **Heat Transfer Coefficient**: 5-20 kW/m²·K for helium at 8 MPa (ITER)
- **Reynolds Number**: 5,000-50,000 for turbulent flow
- **Pressure Drop**: 0.1-1.0 MPa for first wall cooling
- **Coolant Temperature Rise**: 200-500 K for extreme heat flux (>8 MW/m²)

### Key Findings

- For 10 MW/m² heat flux, optimal designs typically require:
  - Channel diameter: 5-8 mm
  - Channel spacing: 8-15 mm
  - Flow velocity: 30-50 m/s (helium)
  - Heat transfer coefficient: 8-15 kW/m²·K
  - Pressure drop: 0.5-2.0 MPa
  - Coolant temperature rise: 300-500 K

- Single-channel cooling at extreme heat flux requires high mass flow rates and may approach practical limits
- Real fusion reactors often use multiple parallel channels or impinging jet cooling for better performance

### Implementation Details

**C++ Backend:**
- `CoolantProperties` class: Temperature-dependent coolant properties
- `CoolingChannel` class: Channel geometry and flow analysis
- Efficient calculations for optimization loops

**Python Frontend:**
- `scipy.optimize.minimize` for constrained optimization
- Comprehensive parametric sweeps
- High-fidelity visualization with matplotlib
- Literature validation and reporting

## Comprehensive Material Selection Study (Kabuki Test Case)

### Overview

The **Kabuki Test Case** (`test_kabuki_case.py`) is a comprehensive parametric material selection study that exercises all built functionality to provide complete material selection guidance for fusion reactor first wall applications.

### Features

- **Multi-Material Comparison**: Tungsten, ferritic-martensitic steel, and SiC/SiC composite
- **Comprehensive Analysis**: Steady-state thermal, transient, neutron damage, cooling optimization, UQ, and integrated lifetime predictions
- **High-Fidelity Visualizations**: 8 comprehensive multi-panel figures with literature validation
- **Research Report**: Complete scientific report with literature-backed rationale

### Running the Kabuki Test Case

```bash
cd calculations/python/test
python test_kabuki_case.py
```

This will:
1. Load all available materials from JSON files
2. Perform parametric sweeps across heat flux range (5-15 MW/m²)
3. Run all analysis types for each material
4. Generate 8 high-fidelity visualization figures
5. Save all results to `calculations/results/` directory

### Generated Outputs

**Figures:**
- `kabuki_material_comparison_matrix.png` - Comprehensive material comparison matrix
- `kabuki_steady_state_comparison.png` - Steady-state thermal performance
- `kabuki_transient_comparison.png` - Transient behavior (startup/shutdown)
- `kabuki_damage_comparison.png` - Neutron damage evolution
- `kabuki_cooling_comparison.png` - Cooling channel optimization results
- `kabuki_uq_comparison.png` - Uncertainty quantification comparison
- `kabuki_lifetime_predictions.png` - Integrated lifetime predictions
- `kabuki_summary_dashboard.png` - Comprehensive summary dashboard

**Research Report:**
- `docs/kabuki_case_research_report.md` - Complete scientific report with:
  - Executive summary
  - Methodology
  - Detailed results for each analysis type
  - Material selection recommendations
  - Literature validation
  - References

### Key Findings

- **Tungsten** is optimal for extreme heat flux (>8 MW/m²) with superior radiation resistance
- **Steel** is suitable for structural components at moderate heat flux (<6 MW/m²)
- **SiC Composite** offers low-activation alternative for moderate heat flux applications
- Neutron-induced thermal conductivity degradation is the dominant lifetime-limiting factor
- All materials require replacement after 1-4 years depending on neutron flux

See the [research report](docs/kabuki_case_research_report.md) for complete analysis and recommendations.

## Future Work

- [X] Implement temperature-dependent material properties
- [X] Add transient thermal analysis for startup/shutdown
- [X] Include neutron damage modeling
- [X] Optimize cooling channel design
- [X] Perform uncertainty quantification
- [X] Develop Parametric material selection all Encompassing Test Case
- [X] Translate into analysis toolset (Likely End point for indy study) 
- [ ] Add 3D finite element analysis

## Contributing

Contributions are welcome! Please see CONTRIBUTING.md for guidelines.

## References

1. ITER Physics Basis, Nuclear Fusion (2007)
2. Zinkle, S.J., & Snead, L.L. "Designing Radiation Resistance in Materials for Fusion Energy" Annual Review of Materials Research (2014)
3. Rieth, M., et al. "Recent progress in research on tungsten materials for nuclear fusion applications in Europe" Journal of Nuclear Materials (2013)
4. Norgett, M.J., Robinson, M.T., & Torrens, I.M. "A proposed method of calculating displacement dose rates" Nuclear Engineering and Design (1975) - NRT model for DPA calculation
5. Gilbert, M.R., et al. "Neutron-induced dpa, transmutations, gas production, and helium embrittlement of fusion materials" Journal of Nuclear Materials (2015)
6. Hasegawa, A., et al. "Recent advances in understanding of irradiation effects in RAFM steels for fusion reactor applications" Journal of Nuclear Materials (2016)

## License

MIT License - See LICENSE file for details

## Contact

For questions or collaboration opportunities, please open an issue or contact the repository maintainers.

---

**Disclaimer**: This analysis is for educational and research purposes. Actual fusion reactor design requires comprehensive multi-physics analysis, experimental validation, and adherence to nuclear safety standards.