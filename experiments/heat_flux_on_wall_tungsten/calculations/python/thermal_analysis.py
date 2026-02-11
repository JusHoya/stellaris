"""
Python wrapper for C++ thermal analysis backend.

This module provides a high-level Python interface to the C++ thermal
analysis engine, enabling easy integration with visualization and
data analytics tools.
"""

import numpy as np
import os
import sys
from pathlib import Path

# Try relative import first (when used as package), fall back to absolute (when imported directly)
try:
    from .material_library import MaterialLibrary
except ImportError:
    # Fall back to absolute import when running as script
    from material_library import MaterialLibrary


# Check Python version matches what the module was built for
expected_major, expected_minor = 3, 12
if sys.version_info.major != expected_major or sys.version_info.minor != expected_minor:
    import warnings
    warnings.warn(
        f"thermal_analysis_py was built for Python {expected_major}.{expected_minor}, "
        f"but you're using Python {sys.version_info.major}.{sys.version_info.minor}. "
        "This may cause import errors."
    )

# Add DLL directory to Windows DLL search path BEFORE importing
if sys.platform == 'win32':
    # Add current directory (where .pyd and .dll should be)
    dll_dir = Path(__file__).parent
    os.add_dll_directory(str(dll_dir))
    
    # Add Python executable directory (venv)
    python_dir = Path(sys.executable).parent
    os.add_dll_directory(str(python_dir))
    
    # Add base Python installation directory (CRITICAL for finding DLLs)
    python_base = Path(sys.base_prefix)
    os.add_dll_directory(str(python_base))
    
    # Add base Python DLLs subdirectory (where most DLLs are)
    python_dlls = python_base / "DLLs"
    if python_dlls.exists():
        os.add_dll_directory(str(python_dlls))
    
    # Also add to PATH for older Python versions or compatibility
    current_path = os.environ.get('PATH', '')
    dll_paths = [
        str(dll_dir),
        str(python_dir),
        str(python_base),
        str(python_dlls) if python_dlls.exists() else None
    ]
    for dll_path in dll_paths:
        if dll_path and dll_path not in current_path:
            os.environ['PATH'] = dll_path + os.pathsep + os.environ.get('PATH', '')

# Try to import the compiled C++ module
try:
    import thermal_analysis_py
except ImportError as e:
    raise ImportError(
        f"Could not import thermal_analysis_py: {e}\n"
        "Please ensure:\n"
        f"  1. The module is built for Python {sys.version_info.major}.{sys.version_info.minor}\n"
        f"  2. python{sys.version_info.major}{sys.version_info.minor}.dll is in the same directory\n"
        "  3. Visual C++ Redistributables are installed\n"
        "  4. All DLL dependencies are available\n"
        f"  5. Base Python DLLs directory exists: {Path(sys.base_prefix) / 'DLLs'}\n"
        "To rebuild:\n"
        "  cd calculations/cpp\n"
        "  Remove-Item -Recurse -Force build\n"
        "  .\\build.bat\n"
        "\n"
        "To install Visual C++ Redistributables:\n"
        "  winget install Microsoft.VCRedist.2015+.x64"
    )


class ThermalResult:
    """Wrapper for C++ ThermalResult with additional Python methods."""
    
    def __init__(self, cpp_result):
        self.max_temperature = cpp_result.max_temperature
        self.back_surface_temp = cpp_result.back_surface_temp
        self.temperature_drop = cpp_result.temperature_drop
        self.temperature_profile = np.array(cpp_result.temperature_profile)
        # Phase 2: Enhanced solver diagnostics
        self.iterations = getattr(cpp_result, 'iterations', 0)
        self.converged = getattr(cpp_result, 'converged', False)
        self.final_error = getattr(cpp_result, 'final_error', 0.0)
        self.convergence_history = getattr(cpp_result, 'convergence_history', [])
        self._cpp_result = cpp_result
    
    def __repr__(self):
        return (f"ThermalResult(max_temp={self.max_temperature:.2f}°C, "
                f"back_temp={self.back_surface_temp:.2f}°C, "
                f"drop={self.temperature_drop:.2f}°C, "
                f"converged={self.converged})")
    
    def to_dict(self):
        """Convert to dictionary for easy serialization."""
        return {
            'max_temperature': self.max_temperature,
            'back_surface_temp': self.back_surface_temp,
            'temperature_drop': self.temperature_drop,
            'temperature_profile': self.temperature_profile.tolist(),
            'iterations': self.iterations,
            'converged': self.converged,
            'final_error': self.final_error,
            'convergence_history': self.convergence_history
        }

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

class ThermalAnalysis:
    """
    High-level Python interface for thermal analysis.
    
    Now supports loading materials from files (Phase 3)!
    
    Example with material from file:
        >>> from calculations.python.thermal_analysis import ThermalAnalysis, MaterialLibrary
        >>> library = MaterialLibrary()
        >>> material = library.load_from_json('tungsten_properties.json')
        >>> analyzer = ThermalAnalysis(material=material, use_temp_dependent=True)
        >>> result = analyzer.run_analysis(heat_flux=10e6, coolant_temp=300)
    """
    
    def __init__(self, k=170.0, h=7000.0, thickness=0.01, 
                 material=None, use_temp_dependent=True):
            """
            Initialize thermal analyzer.
            
            Args:
                k: Thermal conductivity (W/m·K), default 170.0 for tungsten
                (ignored if material is provided)
                h: Heat transfer coefficient (W/m²·K), default 7000.0
                thickness: Wall thickness (m), default 0.01 (1 cm)
                material: MaterialProperties object (optional)
                use_temp_dependent: Enable temperature-dependent properties (default True)
            """
            if material is not None:
                self.analyzer = thermal_analysis_py.ThermalAnalyzer(
                    material, h, thickness, use_temp_dependent
                )
                self.material = material
            else:
                self.analyzer = thermal_analysis_py.ThermalAnalyzer(k, h, thickness)
                self.material = thermal_analysis_py.MaterialProperties(k)
            
            self.k = k
            self.h = h
            self.thickness = thickness
            self.use_temp_dependent = use_temp_dependent
    
    def run_analysis(self, heat_flux, coolant_temp, n_profile_points=100):
        """
        Run thermal analysis.
        
        Args:
            heat_flux: Heat flux in W/m²
            coolant_temp: Coolant temperature in °C
            n_profile_points: Number of points in temperature profile
        
        Returns:
            ThermalResult object with analysis results
        """
        cpp_result = self.analyzer.analyze(heat_flux, coolant_temp)
        return ThermalResult(cpp_result)
    
    def compute_profile(self, heat_flux, coolant_temp, n_points=100):
        """
        Compute temperature profile through wall.
        
        Args:
            heat_flux: Heat flux in W/m²
            coolant_temp: Coolant temperature in °C
            n_points: Number of points in profile
        
        Returns:
            numpy array of temperatures
        """
        profile = self.analyzer.compute_profile(heat_flux, coolant_temp, n_points)
        return np.array(profile)
    
    def save_results(self, result, filename):
        """
        Save results to CSV file.
        
        Args:
            result: ThermalResult object
            filename: Output filename
        """
        self.analyzer.save_results(result._cpp_result, filename)
    
    def get_properties(self):
        """Get material and geometry properties."""
        props = {
            'heat_transfer_coefficient': self.analyzer.get_heat_transfer_coefficient(),
            'thickness': self.analyzer.get_thickness(),
            'temperature_dependent': self.analyzer.is_temperature_dependent(),
            'material_name': self.material.get_material_name()
        }
        
        if self.analyzer.is_temperature_dependent():
            props['thermal_conductivity'] = 'temperature-dependent'
            props['k_at_300C'] = self.analyzer.get_thermal_conductivity_at_temp(300.0)
            props['k_at_1000C'] = self.analyzer.get_thermal_conductivity_at_temp(1000.0)
            props['k_at_2000C'] = self.analyzer.get_thermal_conductivity_at_temp(2000.0)
        else:
            props['thermal_conductivity'] = self.analyzer.get_thermal_conductivity()
        
        return props

    @staticmethod
    def create_from_material_file(filename: str, material_name: str = None, 
                                    h: float = 7000.0, thickness: float = 0.01,
                                    use_temp_dependent: bool = True):
        """
        Create ThermalAnalysis from material file (Phase 3).
        
        Args:
            filename: JSON filename (e.g., 'tungsten_properties.json')
            material_name: Name of material in file (uses first if None)
            h: Heat transfer coefficient (W/m²·K)
            thickness: Wall thickness (m)
            use_temp_dependent: Enable temperature-dependent properties
        
        Returns:
            ThermalAnalysis instance
        """
        library = MaterialLibrary()
        material = library.load_from_json(filename, material_name)
        return ThermalAnalysis(material=material, h=h, thickness=thickness, 
                                use_temp_dependent=use_temp_dependent)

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

class NeutronDamageResult:
    """Wrapper for C++ NeutronDamageResult."""
    
    def __init__(self, cpp_result):
        self.dpa = cpp_result.dpa
        self.exposure_time = cpp_result.exposure_time
        self.neutron_flux = cpp_result.neutron_flux
        self.thermal_conductivity_reduction = cpp_result.thermal_conductivity_reduction
        self.swelling_strain = cpp_result.swelling_strain
        self.embrittlement_factor = cpp_result.embrittlement_factor
        self.lifetime_exceeded = cpp_result.lifetime_exceeded
        self._cpp_result = cpp_result
    
    def __repr__(self):
        return (f"NeutronDamageResult(dpa={self.dpa:.4f}, "
                f"k_reduction={self.thermal_conductivity_reduction:.3f}, "
                f"lifetime_exceeded={self.lifetime_exceeded})")
    
    def to_dict(self):
        return {
            'dpa': self.dpa,
            'exposure_time': self.exposure_time,
            'neutron_flux': self.neutron_flux,
            'thermal_conductivity_reduction': self.thermal_conductivity_reduction,
            'swelling_strain': self.swelling_strain,
            'embrittlement_factor': self.embrittlement_factor,
            'lifetime_exceeded': self.lifetime_exceeded
        }

class NeutronDamageModel:
    """Python wrapper for neutron damage modeling."""
    
    def __init__(self, material_name="tungsten", **kwargs):
        self.model = thermal_analysis_py.NeutronDamageModel(material_name, **kwargs)
    
    @staticmethod
    def tungsten():
        """Create tungsten damage model."""
        return NeutronDamageModel._from_cpp(thermal_analysis_py.NeutronDamageModel.tungsten())
    
    @staticmethod
    def steel():
        """Create steel damage model."""
        return NeutronDamageModel._from_cpp(thermal_analysis_py.NeutronDamageModel.steel())
    
    @staticmethod
    def _from_cpp(cpp_model):
        """Create from C++ model."""
        instance = NeutronDamageModel.__new__(NeutronDamageModel)
        instance.model = cpp_model
        return instance
    
    def calculate_damage(self, neutron_flux, exposure_time):
        """Calculate damage for given exposure."""
        result = self.model.calculate_damage(neutron_flux, exposure_time)
        return NeutronDamageResult(result)
    
    def calculate_damage_history(self, neutron_flux, total_time, time_steps=100):
        """Calculate damage accumulation over time."""
        history = self.model.calculate_damage_history(neutron_flux, total_time, time_steps)
        return [NeutronDamageResult(r) for r in history]
    
    def predict_lifetime(self, neutron_flux):
        """Predict material lifetime."""
        return self.model.predict_lifetime(neutron_flux)
    
    def get_material_name(self):
        return self.model.get_material_name()
    
    def get_max_dpa_lifetime(self):
        return self.model.get_max_dpa_lifetime()                           