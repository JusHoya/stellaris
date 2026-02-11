# Thermal Analysis Tools for Fusion Power Plant Models

A comprehensive toolset for thermal analysis of fusion reactor first wall components, extracted and refactored from the `heat_flux_on_wall_tungsten` experiment. This toolset provides modular components for integration into analytical fusion power plant models.

## Overview

This package provides:

- **Steady-state thermal analysis** with temperature-dependent material properties
- **Transient thermal analysis** for startup, shutdown, and operational transients
- **Neutron damage modeling** with lifetime predictions
- **Cooling channel optimization** with constraint handling
- **Uncertainty quantification** with Monte Carlo simulation and sensitivity analysis
- **Material and coolant libraries** for property management
- **Visualization and data processing utilities**

## Installation

### Prerequisites

- Python 3.12.x (required for C++ module compatibility)
- Visual C++ Redistributables (for Windows)
- Required Python packages (see below)

### Dependencies

The toolset requires the compiled C++ module `thermal_analysis_py.pyd` from the original experiment. This module must be built and located at:

```
fusion_energy/experiments/heat_flux_on_wall_tungsten/calculations/python/thermal_analysis_py.pyd
```

### Python Packages

Install required packages:

```bash
pip install numpy matplotlib pandas scipy
```

Optional (for Sobol sensitivity analysis):

```bash
pip install SALib
```

### Building the C++ Module

If the C++ module is not already built:

```bash
cd fusion_energy/experiments/heat_flux_on_wall_tungsten/calculations/cpp
.\build.bat
```

This will compile the module and copy it to the appropriate location.

## Quick Start

### Basic Steady-State Analysis

```python
from thermal.analysis.steady_state import analyze_steady_state

# Run analysis with tungsten
result = analyze_steady_state(
    heat_flux=10e6,  # 10 MW/m²
    coolant_temp=300.0,  # 300°C
    material_file='tungsten_properties.json',
    material_name='tungsten',
    h=11000.0,  # 11 kW/m²·K
    thickness=0.01  # 1 cm
)

print(f"Max temperature: {result.max_temperature:.2f}°C")
print(f"Back surface temp: {result.back_surface_temp:.2f}°C")
```

### Transient Analysis

```python
from thermal.analysis.transient import analyze_startup

# Analyze reactor startup
result = analyze_startup(
    initial_temp=300.0,
    heat_flux=10e6,
    coolant_temp=300.0,
    total_time=100.0,  # 100 seconds
    material_file='tungsten_properties.json',
    material_name='tungsten'
)

print(f"Final temperature: {result.max_temperature_history[-1]:.2f}°C")
```

### Neutron Damage Analysis

```python
from thermal.analysis.neutron_damage import calculate_damage, predict_lifetime

# Calculate damage after 1 year
damage = calculate_damage(
    neutron_flux=1e18,  # n/m²·s
    exposure_time=365.25*24*3600,  # 1 year
    material='tungsten'
)

print(f"DPA: {damage.dpa:.2f}")
print(f"Thermal conductivity reduction: {damage.thermal_conductivity_reduction:.3f}")

# Predict lifetime
lifetime = predict_lifetime(neutron_flux=1e18, material='tungsten')
print(f"Predicted lifetime: {lifetime/(365.25*24*3600):.2f} years")
```

### Cooling Channel Optimization

```python
from thermal.analysis.cooling_optimization import optimize_cooling_channel

# Optimize cooling channel design
result = optimize_cooling_channel(
    heat_flux=10e6,
    coolant_temp=300.0,
    material_file='tungsten_properties.json',
    material_name='tungsten',
    max_pressure_drop=2e6,  # 2 MPa
    max_pumping_power=500e3,  # 500 kW
    max_dT_coolant=500.0  # 500 K
)

print(f"Optimal diameter: {result.optimal_diameter*1000:.2f} mm")
print(f"Min temperature: {result.min_temperature:.2f}°C")
```

## Package Structure

```
thermal/
├── __init__.py                 # Package initialization
├── _cpp_module.py              # C++ module import utility
├── README.md                    # This file
├── analysis/                   # Analysis modules
│   ├── __init__.py
│   ├── steady_state.py         # Steady-state thermal analysis
│   ├── transient.py            # Transient thermal analysis
│   ├── neutron_damage.py       # Neutron damage modeling
│   ├── cooling_optimization.py # Cooling channel optimization
│   └── uncertainty_quantification.py  # UQ and sensitivity analysis
├── data/                       # Data libraries
│   ├── __init__.py
│   ├── material_library.py     # Material properties management
│   ├── coolant_library.py      # Coolant properties management
│   └── materials/              # Material property JSON files
│       ├── tungsten_properties.json
│       ├── steel_properties.json
│       └── sic_composite_properties.json
├── utils/                      # Utility modules
│   ├── __init__.py
│   ├── visualization.py        # Plotting and visualization
│   └── data_processing.py     # Data analysis utilities
└── examples/                   # Example scripts
    ├── __init__.py
    ├── basic_analysis.py       # Basic usage example
    ├── material_comparison.py  # Material selection example
    ├── lifetime_analysis.py    # Integrated lifetime prediction
    └── power_plant_integration.py  # Plant model integration
```

## API Reference

### Analysis Modules

#### Steady-State Analysis

**`analyze_steady_state()`**

Perform steady-state thermal analysis.

**Parameters:**
- `heat_flux` (float): Heat flux on plasma-facing surface (W/m²)
- `coolant_temp` (float): Coolant temperature (°C)
- `material_file` (str, optional): Path to material JSON file
- `material_name` (str, optional): Name of material in JSON file
- `h` (float): Heat transfer coefficient (W/m²·K)
- `thickness` (float): Wall thickness (m)
- `use_temp_dependent` (bool): Use temperature-dependent properties

**Returns:** `SteadyStateResult` object

#### Transient Analysis

**`analyze_startup()`**, **`analyze_shutdown()`**, **`analyze_transient()`**

Perform transient thermal analysis for startup, shutdown, or general transients.

**Parameters:**
- `initial_temp` (float or array): Initial temperature (°C)
- `heat_flux` (float): Heat flux (W/m²) - for startup
- `coolant_temp` (float): Coolant temperature (°C)
- `total_time` (float): Total simulation time (s)
- Additional material and geometry parameters

**Returns:** `TransientResult` object

#### Neutron Damage

**`calculate_damage()`**, **`calculate_damage_history()`**, **`predict_lifetime()`**

Calculate neutron damage, damage history, or predict material lifetime.

**Parameters:**
- `neutron_flux` (float): Neutron flux (n/m²·s)
- `exposure_time` (float): Exposure time (s)
- `material` (str): Material name ('tungsten' or 'steel')

**Returns:** `NeutronDamageResult` or list of results

#### Cooling Optimization

**`optimize_cooling_channel()`**

Optimize cooling channel design to minimize wall temperature.

**Parameters:**
- `heat_flux` (float): Heat flux (W/m²)
- `coolant_temp` (float): Coolant temperature (°C)
- `max_pressure_drop` (float): Maximum pressure drop (Pa)
- `max_pumping_power` (float): Maximum pumping power (W)
- `max_dT_coolant` (float): Maximum coolant temperature rise (K)
- Additional material and geometry parameters

**Returns:** `CoolingOptimizationResult` object

#### Uncertainty Quantification

**`UncertaintyQuantification`** class

Perform Monte Carlo simulation and sensitivity analysis.

**Methods:**
- `set_default_uncertainties()`: Set default uncertainty distributions
- `monte_carlo_simulation()`: Run Monte Carlo simulation
- `sobol_sensitivity_analysis()`: Perform Sobol sensitivity analysis
- `compute_statistics()`: Compute statistical summary
- `plot_uncertainty_propagation()`: Create visualization

### Data Libraries

#### Material Library

**`MaterialLibrary`** class

Load and manage material properties from JSON files.

**Methods:**
- `load_from_json()`: Load material from JSON file
- `get_material()`: Get material from cache
- `list_available_materials()`: List cached materials
- `list_material_files()`: List available JSON files

#### Coolant Library

**`CoolantLibrary`** class

Manage coolant properties.

**Methods:**
- `get_coolant()`: Get coolant properties object
- `list_available_coolants()`: List available coolant types
- `get_coolant_info()`: Get coolant information

### Utilities

#### Visualization

**Functions:**
- `plot_temperature_profile()`: Plot temperature profile through wall
- `plot_transient_history()`: Plot transient temperature history
- `plot_damage_history()`: Plot neutron damage evolution
- `plot_optimization_results()`: Plot cooling optimization results
- `plot_heat_flux_sweep()`: Plot max temperature vs heat flux

#### Data Processing

**Functions:**
- `analyze_results()`: Statistical analysis of results
- `compare_results()`: Compare multiple analysis results
- `export_results()`: Export results to file
- `batch_analysis()`: Run analysis for multiple parameter combinations

## Examples

### Running Examples

Examples are located in the `examples/` directory:

```bash
# Basic analysis
python examples/basic_analysis.py

# Material comparison
python examples/material_comparison.py

# Lifetime analysis
python examples/lifetime_analysis.py

# Power plant integration
python examples/power_plant_integration.py
```

## Integration with Fusion Power Plant Models

The toolset is designed for easy integration into analytical fusion power plant models. Key integration points:

1. **Component-Level Analysis**: Use steady-state and transient analysis for individual first wall components
2. **Lifetime Management**: Use neutron damage modeling to track component degradation
3. **Design Optimization**: Use cooling optimization for design studies
4. **Uncertainty Propagation**: Use UQ framework to assess design margins

### Example Integration

```python
from thermal.analysis.steady_state import analyze_steady_state
from thermal.analysis.neutron_damage import predict_lifetime

class FirstWallComponent:
    def __init__(self, material_file, material_name, thickness, h):
        self.material_file = material_file
        self.material_name = material_name
        self.thickness = thickness
        self.h = h
    
    def analyze(self, heat_flux, coolant_temp):
        return analyze_steady_state(
            heat_flux=heat_flux,
            coolant_temp=coolant_temp,
            material_file=self.material_file,
            material_name=self.material_name,
            h=self.h,
            thickness=self.thickness
        )
    
    def check_lifetime(self, neutron_flux):
        return predict_lifetime(neutron_flux, material=self.material_name)
```

## Material Properties

Material properties are stored in JSON files in `data/materials/`. Supported materials:

- **Tungsten**: High-temperature plasma-facing material
- **Ferritic-Martensitic Steel**: Structural component material
- **SiC/SiC Composite**: Low-activation alternative

Material properties include:
- Temperature-dependent thermal conductivity
- Specific heat capacity (for transient analysis)
- Density (for transient analysis)

## Coolant Properties

Supported coolants:
- **Helium**: Pressurized helium at 8 MPa (default)
- **Water**: Pressurized water
- **Liquid Metal**: High-performance liquid metal coolants

## Validation and References

The analysis tools are validated against fusion reactor engineering literature:

- ITER Physics Basis
- Material property data from fusion materials research
- Neutron damage models (NRT model)
- Heat transfer correlations (Dittus-Boelter, Sieder-Tate)

## Troubleshooting

### C++ Module Import Errors

If you encounter import errors for `thermal_analysis_py`:

1. Verify the module is built: Check that `thermal_analysis_py.pyd` exists in the experiment directory
2. Check Python version: Module is built for Python 3.12
3. Install Visual C++ Redistributables: Required for Windows
4. Check DLL paths: The `_cpp_module.py` utility handles path setup automatically

### Material File Not Found

If material files are not found:

1. Verify JSON files are in `data/materials/` directory
2. Use absolute paths if relative paths fail
3. Check file names match exactly (case-sensitive on some systems)

### Optimization Failures

If cooling optimization fails:

1. Check constraint values are realistic
2. Try different initial guesses
3. Verify material and coolant properties are valid
4. Check that heat flux is within reasonable range

## Contributing

This toolset is extracted from experimental code. When making changes:

1. Maintain backward compatibility with existing experiment code
2. Update documentation for API changes
3. Add tests for new functionality
4. Follow existing code style and structure

## License

MIT License - See LICENSE file for details

## References

1. ITER Physics Basis, Nuclear Fusion (2007)
2. Zinkle, S.J., & Snead, L.L. "Designing Radiation Resistance in Materials for Fusion Energy" Annual Review of Materials Research (2014)
3. Rieth, M., et al. "Recent progress in research on tungsten materials for nuclear fusion applications in Europe" Journal of Nuclear Materials (2013)
4. Norgett, M.J., Robinson, M.T., & Torrens, I.M. "A proposed method of calculating displacement dose rates" Nuclear Engineering and Design (1975)

## Contact

For questions or issues, refer to the main project repository or contact the repository maintainers.

---

**Note**: This analysis is for educational and research purposes. Actual fusion reactor design requires comprehensive multi-physics analysis, experimental validation, and adherence to nuclear safety standards.

