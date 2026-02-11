"""
Transient thermal analysis for fusion reactor first walls.

This module provides functions for analyzing time-dependent temperature
evolution during reactor startup, shutdown, and operational transients.
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional, Union, Callable

from .._cpp_module import get_thermal_analysis_py
from ..data.material_library import MaterialLibrary


@dataclass
class TransientResult:
    """Results from transient thermal analysis."""
    time_points: np.ndarray  # Time points (s)
    temperature_history: list  # Temperature profiles at each time point
    max_temperature_history: np.ndarray  # Maximum temperature over time
    back_surface_temp_history: np.ndarray  # Back surface temperature over time
    final_time: float  # Final simulation time (s)
    time_steps: int  # Number of time steps
    converged: bool  # Whether simulation converged
    
    def get_temperature_at_time(self, t: float) -> Optional[np.ndarray]:
        """Get temperature profile at specific time (interpolated)."""
        if len(self.time_points) == 0:
            return None
        
        # Find closest time point
        idx = np.argmin(np.abs(self.time_points - t))
        return self.temperature_history[idx]
    
    def to_dict(self):
        """Convert to dictionary for serialization."""
        return {
            'time_points': self.time_points.tolist(),
            'temperature_history': [profile.tolist() for profile in self.temperature_history],
            'max_temperature_history': self.max_temperature_history.tolist(),
            'back_surface_temp_history': self.back_surface_temp_history.tolist(),
            'final_time': self.final_time,
            'time_steps': self.time_steps,
            'converged': self.converged
        }


def analyze_startup(
    initial_temp: float,
    heat_flux: float,
    coolant_temp: float,
    total_time: float,
    material: Optional[Union[str, 'thermal_analysis_py.MaterialProperties']] = None,
    material_file: Optional[str] = None,
    material_name: Optional[str] = None,
    h: float = 7000.0,
    thickness: float = 0.01,
    dt: float = 0.0,
    n_spatial_points: int = 100
) -> TransientResult:
    """
    Analyze reactor startup (heat flux ramps from 0 to final value).
    
    Args:
        initial_temp: Initial uniform temperature (°C)
        heat_flux: Final heat flux (W/m²)
        coolant_temp: Coolant temperature (°C)
        total_time: Total simulation time (s)
        material: MaterialProperties object or material name
        material_file: Path to material JSON file
        material_name: Name of material in JSON file
        h: Heat transfer coefficient (W/m²·K)
        thickness: Wall thickness (m)
        dt: Time step (s), auto-calculated if <= 0
        n_spatial_points: Number of spatial points
    
    Returns:
        TransientResult with startup analysis
    """
    thermal_analysis_py = get_thermal_analysis_py()
    
    # Load material
    if material is None:
        if material_file:
            library = MaterialLibrary()
            material = library.load_from_json(material_file, material_name)
        else:
            # Default tungsten
            library = MaterialLibrary()
            material = library.load_from_json('tungsten_properties.json', 'tungsten')
    elif isinstance(material, str):
        library = MaterialLibrary()
        material = library.get_material(material)
        if material is None:
            raise ValueError(f"Material '{material}' not found")
    
    # Create analyzer
    analyzer = thermal_analysis_py.ThermalAnalyzer(
        material, h, thickness, use_temp_dependent=True
    )
    
    # Run startup analysis
    cpp_result = analyzer.analyze_startup(
        float(initial_temp),
        float(heat_flux),
        float(coolant_temp),
        total_time,
        dt,
        n_spatial_points
    )
    
    # Convert to result
    result = TransientResult(
        time_points=np.array(cpp_result.time_points),
        temperature_history=[np.array(profile) for profile in cpp_result.temperature_history],
        max_temperature_history=np.array(cpp_result.max_temperature_history),
        back_surface_temp_history=np.array(cpp_result.back_surface_temp_history),
        final_time=cpp_result.final_time,
        time_steps=cpp_result.time_steps,
        converged=cpp_result.converged
    )
    
    return result


def analyze_shutdown(
    initial_temp: float,
    coolant_temp: float,
    total_time: float,
    material: Optional[Union[str, 'thermal_analysis_py.MaterialProperties']] = None,
    material_file: Optional[str] = None,
    material_name: Optional[str] = None,
    h: float = 7000.0,
    thickness: float = 0.01,
    dt: float = 0.0,
    n_spatial_points: int = 100
) -> TransientResult:
    """
    Analyze reactor shutdown (heat flux goes to zero, natural cooling).
    
    Args:
        initial_temp: Initial temperature (°C) - typically steady-state value
        coolant_temp: Coolant temperature (°C)
        total_time: Total simulation time (s)
        material: MaterialProperties object or material name
        material_file: Path to material JSON file
        material_name: Name of material in JSON file
        h: Heat transfer coefficient (W/m²·K)
        thickness: Wall thickness (m)
        dt: Time step (s), auto-calculated if <= 0
        n_spatial_points: Number of spatial points
    
    Returns:
        TransientResult with shutdown analysis
    """
    thermal_analysis_py = get_thermal_analysis_py()
    
    # Load material
    if material is None:
        if material_file:
            library = MaterialLibrary()
            material = library.load_from_json(material_file, material_name)
        else:
            library = MaterialLibrary()
            material = library.load_from_json('tungsten_properties.json', 'tungsten')
    elif isinstance(material, str):
        library = MaterialLibrary()
        material = library.get_material(material)
        if material is None:
            raise ValueError(f"Material '{material}' not found")
    
    # Create analyzer
    analyzer = thermal_analysis_py.ThermalAnalyzer(
        material, h, thickness, use_temp_dependent=True
    )
    
    # Run shutdown analysis
    cpp_result = analyzer.analyze_shutdown(
        float(initial_temp),
        float(coolant_temp),
        total_time,
        dt,
        n_spatial_points
    )
    
    # Convert to result
    result = TransientResult(
        time_points=np.array(cpp_result.time_points),
        temperature_history=[np.array(profile) for profile in cpp_result.temperature_history],
        max_temperature_history=np.array(cpp_result.max_temperature_history),
        back_surface_temp_history=np.array(cpp_result.back_surface_temp_history),
        final_time=cpp_result.final_time,
        time_steps=cpp_result.time_steps,
        converged=cpp_result.converged
    )
    
    return result


def analyze_transient(
    initial_temp: Union[float, np.ndarray],
    heat_flux_func: Callable[[float], float],
    coolant_temp_func: Callable[[float], float],
    total_time: float,
    material: Optional[Union[str, 'thermal_analysis_py.MaterialProperties']] = None,
    material_file: Optional[str] = None,
    material_name: Optional[str] = None,
    h: float = 7000.0,
    thickness: float = 0.01,
    dt: float = 0.0,
    n_spatial_points: int = 100
) -> TransientResult:
    """
    Analyze general transient with time-varying boundary conditions.
    
    Args:
        initial_temp: Initial temperature (°C) - can be float (uniform) or array (profile)
        heat_flux_func: Function heat_flux(t) returning heat flux at time t (W/m²)
        coolant_temp_func: Function coolant_temp(t) returning coolant temp at time t (°C)
        total_time: Total simulation time (s)
        material: MaterialProperties object or material name
        material_file: Path to material JSON file
        material_name: Name of material in JSON file
        h: Heat transfer coefficient (W/m²·K)
        thickness: Wall thickness (m)
        dt: Time step (s), auto-calculated if <= 0
        n_spatial_points: Number of spatial points
    
    Returns:
        TransientResult with transient analysis
    """
    thermal_analysis_py = get_thermal_analysis_py()
    
    # Load material
    if material is None:
        if material_file:
            library = MaterialLibrary()
            material = library.load_from_json(material_file, material_name)
        else:
            library = MaterialLibrary()
            material = library.load_from_json('tungsten_properties.json', 'tungsten')
    elif isinstance(material, str):
        library = MaterialLibrary()
        material = library.get_material(material)
        if material is None:
            raise ValueError(f"Material '{material}' not found")
    
    # Create analyzer
    analyzer = thermal_analysis_py.ThermalAnalyzer(
        material, h, thickness, use_temp_dependent=True
    )
    
    # Wrap Python functions for C++
    def wrapped_heat_flux(t):
        return float(heat_flux_func(t))
    
    def wrapped_coolant_temp(t):
        return float(coolant_temp_func(t))
    
    # Convert initial_temp to list
    if isinstance(initial_temp, (int, float)):
        initial_temp_list = [float(initial_temp)]
    else:
        initial_temp_list = [float(x) for x in initial_temp]
    
    # Run transient analysis
    cpp_result = analyzer.analyze_transient(
        initial_temp_list,
        wrapped_heat_flux,
        wrapped_coolant_temp,
        total_time,
        dt,
        n_spatial_points
    )
    
    # Convert to result
    result = TransientResult(
        time_points=np.array(cpp_result.time_points),
        temperature_history=[np.array(profile) for profile in cpp_result.temperature_history],
        max_temperature_history=np.array(cpp_result.max_temperature_history),
        back_surface_temp_history=np.array(cpp_result.back_surface_temp_history),
        final_time=cpp_result.final_time,
        time_steps=cpp_result.time_steps,
        converged=cpp_result.converged
    )
    
    return result

