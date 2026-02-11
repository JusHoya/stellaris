"""
Neutron damage modeling for fusion reactor materials.

This module provides functions for calculating neutron-induced damage,
including DPA accumulation, thermal conductivity degradation, swelling,
and material lifetime predictions.
"""

import numpy as np
from dataclasses import dataclass
from typing import List, Optional

from .._cpp_module import get_thermal_analysis_py


@dataclass
class NeutronDamageResult:
    """Results from neutron damage calculation."""
    dpa: float  # Displacement per atom
    exposure_time: float  # Exposure time (s)
    neutron_flux: float  # Neutron flux (n/m²·s)
    thermal_conductivity_reduction: float  # k/k0 ratio
    swelling_strain: float  # Volumetric swelling strain
    embrittlement_factor: float  # Embrittlement factor (0-1)
    lifetime_exceeded: bool  # Whether lifetime limit exceeded
    
    def to_dict(self):
        """Convert to dictionary for serialization."""
        return {
            'dpa': self.dpa,
            'exposure_time': self.exposure_time,
            'neutron_flux': self.neutron_flux,
            'thermal_conductivity_reduction': self.thermal_conductivity_reduction,
            'swelling_strain': self.swelling_strain,
            'embrittlement_factor': self.embrittlement_factor,
            'lifetime_exceeded': self.lifetime_exceeded
        }


def calculate_damage(
    neutron_flux: float,
    exposure_time: float,
    material: str = 'tungsten'
) -> NeutronDamageResult:
    """
    Calculate neutron damage for given exposure.
    
    Args:
        neutron_flux: Neutron flux (n/m²·s)
        exposure_time: Exposure time (s)
        material: Material name ('tungsten' or 'steel')
    
    Returns:
        NeutronDamageResult with damage metrics
    
    Example:
        >>> result = calculate_damage(
        ...     neutron_flux=1e18,
        ...     exposure_time=365.25*24*3600  # 1 year
        ... )
        >>> print(f"DPA: {result.dpa:.2f}")
    """
    thermal_analysis_py = get_thermal_analysis_py()
    
    # Create damage model
    if material.lower() == 'tungsten':
        model = thermal_analysis_py.NeutronDamageModel.tungsten()
    elif material.lower() == 'steel':
        model = thermal_analysis_py.NeutronDamageModel.steel()
    else:
        raise ValueError(f"Unknown material: {material}. Use 'tungsten' or 'steel'")
    
    # Calculate damage
    cpp_result = model.calculate_damage(neutron_flux, exposure_time)
    
    # Convert to result
    result = NeutronDamageResult(
        dpa=cpp_result.dpa,
        exposure_time=cpp_result.exposure_time,
        neutron_flux=cpp_result.neutron_flux,
        thermal_conductivity_reduction=cpp_result.thermal_conductivity_reduction,
        swelling_strain=cpp_result.swelling_strain,
        embrittlement_factor=cpp_result.embrittlement_factor,
        lifetime_exceeded=cpp_result.lifetime_exceeded
    )
    
    return result


def calculate_damage_history(
    neutron_flux: float,
    total_time: float,
    material: str = 'tungsten',
    time_steps: int = 100
) -> List[NeutronDamageResult]:
    """
    Calculate damage accumulation over time.
    
    Args:
        neutron_flux: Neutron flux (n/m²·s)
        total_time: Total exposure time (s)
        material: Material name ('tungsten' or 'steel')
        time_steps: Number of time steps
    
    Returns:
        List of NeutronDamageResult objects at each time step
    """
    thermal_analysis_py = get_thermal_analysis_py()
    
    # Create damage model
    if material.lower() == 'tungsten':
        model = thermal_analysis_py.NeutronDamageModel.tungsten()
    elif material.lower() == 'steel':
        model = thermal_analysis_py.NeutronDamageModel.steel()
    else:
        raise ValueError(f"Unknown material: {material}. Use 'tungsten' or 'steel'")
    
    # Calculate history
    cpp_history = model.calculate_damage_history(neutron_flux, total_time, time_steps)
    
    # Convert to results
    results = []
    for cpp_result in cpp_history:
        result = NeutronDamageResult(
            dpa=cpp_result.dpa,
            exposure_time=cpp_result.exposure_time,
            neutron_flux=cpp_result.neutron_flux,
            thermal_conductivity_reduction=cpp_result.thermal_conductivity_reduction,
            swelling_strain=cpp_result.swelling_strain,
            embrittlement_factor=cpp_result.embrittlement_factor,
            lifetime_exceeded=cpp_result.lifetime_exceeded
        )
        results.append(result)
    
    return results


def predict_lifetime(
    neutron_flux: float,
    material: str = 'tungsten'
) -> float:
    """
    Predict material lifetime based on neutron flux.
    
    Args:
        neutron_flux: Neutron flux (n/m²·s)
        material: Material name ('tungsten' or 'steel')
    
    Returns:
        Predicted lifetime in seconds
    """
    thermal_analysis_py = get_thermal_analysis_py()
    
    # Create damage model
    if material.lower() == 'tungsten':
        model = thermal_analysis_py.NeutronDamageModel.tungsten()
    elif material.lower() == 'steel':
        model = thermal_analysis_py.NeutronDamageModel.steel()
    else:
        raise ValueError(f"Unknown material: {material}. Use 'tungsten' or 'steel'")
    
    # Predict lifetime
    lifetime_seconds = model.predict_lifetime(neutron_flux)
    
    return lifetime_seconds

