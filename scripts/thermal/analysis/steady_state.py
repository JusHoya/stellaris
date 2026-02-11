"""
Steady-state thermal analysis for fusion reactor first walls.

This module provides functions for analyzing steady-state temperature
distributions in fusion reactor first wall components.
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional, Union

from .._cpp_module import get_thermal_analysis_py
from ..data.material_library import MaterialLibrary


@dataclass
class SteadyStateResult:
    """Results from steady-state thermal analysis."""
    max_temperature: float  # Maximum temperature (°C)
    back_surface_temp: float  # Temperature at coolant interface (°C)
    temperature_drop: float  # Temperature drop across wall (°C)
    temperature_profile: np.ndarray  # Temperature profile through wall
    iterations: int = 0  # Number of iterations (for temp-dependent)
    converged: bool = True  # Whether solution converged
    final_error: float = 0.0  # Final convergence error
    convergence_history: list = None  # Convergence history
    
    def __post_init__(self):
        if self.convergence_history is None:
            self.convergence_history = []
    
    def to_dict(self):
        """Convert to dictionary for serialization."""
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


def analyze_steady_state(
    heat_flux: float,
    coolant_temp: float,
    material: Optional[Union[str, 'thermal_analysis_py.MaterialProperties']] = None,
    material_file: Optional[str] = None,
    material_name: Optional[str] = None,
    h: float = 7000.0,
    thickness: float = 0.01,
    k: Optional[float] = None,
    use_temp_dependent: bool = True,
    n_profile_points: int = 100
) -> SteadyStateResult:
    """
    Perform steady-state thermal analysis.
    
    Args:
        heat_flux: Heat flux on plasma-facing surface (W/m²)
        coolant_temp: Coolant temperature (°C)
        material: MaterialProperties object or material name string
        material_file: Path to material JSON file (relative to data/materials/)
        material_name: Name of material in JSON file
        h: Heat transfer coefficient (W/m²·K)
        thickness: Wall thickness (m)
        k: Thermal conductivity (W/m·K) - only used if material not provided
        use_temp_dependent: Use temperature-dependent properties
        n_profile_points: Number of points in temperature profile
    
    Returns:
        SteadyStateResult with analysis results
    
    Example:
        >>> result = analyze_steady_state(
        ...     heat_flux=10e6,
        ...     coolant_temp=300,
        ...     material_file='tungsten_properties.json',
        ...     material_name='tungsten'
        ... )
        >>> print(f"Max temperature: {result.max_temperature:.2f}°C")
    """
    thermal_analysis_py = get_thermal_analysis_py()
    
    # Load material
    if material is None:
        if material_file:
            library = MaterialLibrary()
            material = library.load_from_json(material_file, material_name)
        elif k is not None:
            material = thermal_analysis_py.MaterialProperties(k)
            use_temp_dependent = False
        else:
            # Default to tungsten constant properties
            material = thermal_analysis_py.MaterialProperties(170.0)
            use_temp_dependent = False
    elif isinstance(material, str):
        # Material name string - try to load from library
        library = MaterialLibrary()
        material = library.get_material(material)
        if material is None:
            raise ValueError(f"Material '{material}' not found in library")
    
    # Create analyzer
    analyzer = thermal_analysis_py.ThermalAnalyzer(
        material, h, thickness, use_temp_dependent
    )
    
    # Run analysis
    cpp_result = analyzer.analyze(heat_flux, coolant_temp)
    
    # Convert to result object
    result = SteadyStateResult(
        max_temperature=cpp_result.max_temperature,
        back_surface_temp=cpp_result.back_surface_temp,
        temperature_drop=cpp_result.temperature_drop,
        temperature_profile=np.array(cpp_result.temperature_profile),
        iterations=getattr(cpp_result, 'iterations', 0),
        converged=getattr(cpp_result, 'converged', True),
        final_error=getattr(cpp_result, 'final_error', 0.0),
        convergence_history=getattr(cpp_result, 'convergence_history', [])
    )
    
    return result

