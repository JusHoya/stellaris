"""
Cooling channel optimization for fusion reactor first walls.

This module provides functions for optimizing cooling channel designs
to minimize wall temperature while respecting engineering constraints.
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional, Union
from scipy.optimize import minimize

from .._cpp_module import get_thermal_analysis_py
from ..data.material_library import MaterialLibrary
from ..data.coolant_library import CoolantLibrary
from .steady_state import analyze_steady_state


@dataclass
class CoolingOptimizationResult:
    """Results from cooling channel optimization."""
    optimal_diameter: float  # Optimal channel diameter (m)
    optimal_spacing: float  # Optimal channel spacing (m)
    optimal_velocity: float  # Optimal flow velocity (m/s)
    min_temperature: float  # Minimum achievable max temperature (°C)
    heat_transfer_coefficient: float  # Heat transfer coefficient (W/m²·K)
    reynolds_number: float  # Reynolds number
    pressure_drop: float  # Pressure drop (Pa)
    pumping_power: float  # Pumping power (W)
    coolant_temperature_rise: float  # Coolant temperature rise (K)
    converged: bool  # Whether optimization converged
    message: str  # Optimization message
    
    def to_dict(self):
        """Convert to dictionary for serialization."""
        return {
            'optimal_diameter': self.optimal_diameter,
            'optimal_spacing': self.optimal_spacing,
            'optimal_velocity': self.optimal_velocity,
            'min_temperature': self.min_temperature,
            'heat_transfer_coefficient': self.heat_transfer_coefficient,
            'reynolds_number': self.reynolds_number,
            'pressure_drop': self.pressure_drop,
            'pumping_power': self.pumping_power,
            'coolant_temperature_rise': self.coolant_temperature_rise,
            'converged': self.converged,
            'message': self.message
        }


def optimize_cooling_channel(
    heat_flux: float,
    coolant_temp: float,
    material: Optional[Union[str, 'thermal_analysis_py.MaterialProperties']] = None,
    material_file: Optional[str] = None,
    material_name: Optional[str] = None,
    coolant_type: str = 'helium',
    max_pressure_drop: float = 2e6,
    max_pumping_power: float = 500e3,
    max_dT_coolant: float = 500.0,
    channel_length: float = 0.5,
    bounds: Optional[list] = None,
    verbose: bool = True
) -> CoolingOptimizationResult:
    """
    Optimize cooling channel design to minimize wall temperature.
    
    Args:
        heat_flux: Heat flux on first wall (W/m²)
        coolant_temp: Coolant bulk temperature (°C)
        material: MaterialProperties object or material name
        material_file: Path to material JSON file
        material_name: Name of material in JSON file
        coolant_type: Coolant type ('helium', 'water', 'liquid_metal')
        max_pressure_drop: Maximum pressure drop (Pa)
        max_pumping_power: Maximum pumping power (W)
        max_dT_coolant: Maximum coolant temperature rise (K)
        channel_length: Channel length (m)
        bounds: Optimization bounds [(d_min, d_max), (s_min, s_max), (v_min, v_max)]
        verbose: Print optimization progress
    
    Returns:
        CoolingOptimizationResult with optimal design
    
    Example:
        >>> result = optimize_cooling_channel(
        ...     heat_flux=10e6,
        ...     coolant_temp=300,
        ...     material_file='tungsten_properties.json'
        ... )
        >>> print(f"Optimal diameter: {result.optimal_diameter*1000:.2f} mm")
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
    
    # Create coolant
    coolant_lib = CoolantLibrary()
    coolant = coolant_lib.get_coolant(coolant_type)
    
    # Default bounds
    if bounds is None:
        bounds = [(0.001, 0.01), (0.002, 0.02), (1.0, 50.0)]  # diameter, spacing, velocity
    
    # Objective function: minimize max temperature
    def objective(x):
        try:
            diameter = x[0]
            spacing = x[1]
            velocity = x[2]
            
            if diameter <= 0 or spacing <= 0 or velocity <= 0:
                return 1e10
            
            channel = thermal_analysis_py.CoolingChannel(
                diameter, spacing, channel_length, coolant, num_channels=1
            )
            channel.set_flow_velocity(velocity)
            
            h = channel.get_heat_transfer_coefficient(coolant_temp)
            
            if h <= 0 or not np.isfinite(h):
                return 1e10
            
            # Run thermal analysis with this h
            result = analyze_steady_state(
                heat_flux=heat_flux,
                coolant_temp=coolant_temp,
                material=material,
                h=h,
                thickness=spacing  # Use spacing as effective thickness
            )
            
            temp = result.max_temperature
            if not np.isfinite(temp) or temp <= 0:
                return 1e10
            
            return temp
        except Exception:
            return 1e10
    
    # Constraints
    def constraint_pressure(x):
        try:
            diameter = x[0]
            spacing = x[1]
            velocity = x[2]
            
            if diameter <= 0 or spacing <= 0 or velocity <= 0:
                return -1e10
            
            channel = thermal_analysis_py.CoolingChannel(
                diameter, spacing, channel_length, coolant, num_channels=1
            )
            channel.set_flow_velocity(velocity)
            
            pressure_drop = channel.get_pressure_drop(coolant_temp)
            
            if not np.isfinite(pressure_drop):
                return -1e10
            
            return max_pressure_drop - pressure_drop
        except Exception:
            return -1e10
    
    def constraint_power(x):
        try:
            diameter = x[0]
            spacing = x[1]
            velocity = x[2]
            
            if diameter <= 0 or spacing <= 0 or velocity <= 0:
                return -1e10
            
            channel = thermal_analysis_py.CoolingChannel(
                diameter, spacing, channel_length, coolant, num_channels=1
            )
            channel.set_flow_velocity(velocity)
            
            power = channel.get_pumping_power(coolant_temp)
            
            if not np.isfinite(power):
                return -1e10
            
            return max_pumping_power - power
        except Exception:
            return -1e10
    
    def constraint_coolant_temp_rise(x):
        try:
            diameter = x[0]
            spacing = x[1]
            velocity = x[2]
            
            if diameter <= 0 or spacing <= 0 or velocity <= 0:
                return -1e10
            
            channel = thermal_analysis_py.CoolingChannel(
                diameter, spacing, channel_length, coolant, num_channels=1
            )
            channel.set_flow_velocity(velocity)
            
            analysis = channel.analyze(coolant_temp, heat_flux)
            
            if not np.isfinite(analysis.coolant_temperature_rise):
                return -1e10
            
            return max_dT_coolant - analysis.coolant_temperature_rise
        except Exception:
            return -1e10
    
    # Initial guesses
    initial_guesses = [
        [0.006, 0.01, 30.0],
        [0.008, 0.012, 25.0],
        [0.005, 0.01, 35.0],
        [0.007, 0.015, 20.0],
        [0.004, 0.008, 40.0],
    ]
    
    best_result = None
    best_value = np.inf
    
    if verbose:
        print("Optimizing cooling channel design...")
        print(f"Constraints: ΔP < {max_pressure_drop/1e6:.1f} MPa, "
              f"P_pump < {max_pumping_power/1e3:.1f} kW, "
              f"ΔT < {max_dT_coolant:.1f} K")
    
    # Try multiple initial guesses
    for i, x0 in enumerate(initial_guesses):
        if verbose:
            print(f"  Trying initial guess {i+1}/{len(initial_guesses)}: "
                  f"D={x0[0]*1000:.1f}mm, P={x0[1]*1000:.1f}mm, V={x0[2]:.1f}m/s")
        
        try:
            # Check if initial guess is feasible
            channel = thermal_analysis_py.CoolingChannel(
                x0[0], x0[1], channel_length, coolant, num_channels=1
            )
            channel.set_flow_velocity(x0[2])
            analysis = channel.analyze(coolant_temp, heat_flux)
            
            violations = []
            if analysis.pressure_drop > max_pressure_drop:
                violations.append(f"ΔP={analysis.pressure_drop/1e6:.3f}MPa")
            if analysis.pumping_power > max_pumping_power:
                violations.append(f"P={analysis.pumping_power/1e3:.2f}kW")
            if analysis.coolant_temperature_rise > max_dT_coolant:
                violations.append(f"ΔT={analysis.coolant_temperature_rise:.1f}K")
            
            if violations and verbose:
                print(f"    Violates constraints: {', '.join(violations)}")
                continue
        except Exception as e:
            if verbose:
                print(f"    Initial guess failed: {e}")
            continue
        
        # Optimize
        result = minimize(
            objective, x0, method='SLSQP', bounds=bounds,
            constraints=[
                {'type': 'ineq', 'fun': constraint_pressure},
                {'type': 'ineq', 'fun': constraint_power},
                {'type': 'ineq', 'fun': constraint_coolant_temp_rise}
            ],
            options={'maxiter': 100, 'ftol': 1e-6}
        )
        
        if result.success and np.isfinite(result.fun):
            if result.fun < best_value:
                best_result = result
                best_value = result.fun
                if verbose:
                    print(f"    Found feasible solution: T_max = {result.fun:.2f}°C")
    
    if best_result is None or not best_result.success:
        raise RuntimeError("Optimization failed to find feasible solution")
    
    # Create final channel and get analysis
    channel = thermal_analysis_py.CoolingChannel(
        best_result.x[0], best_result.x[1], channel_length, coolant, num_channels=1
    )
    channel.set_flow_velocity(best_result.x[2])
    analysis = channel.analyze(coolant_temp, heat_flux)
    
    # Create result
    result = CoolingOptimizationResult(
        optimal_diameter=best_result.x[0],
        optimal_spacing=best_result.x[1],
        optimal_velocity=best_result.x[2],
        min_temperature=best_result.fun,
        heat_transfer_coefficient=analysis.heat_transfer_coefficient,
        reynolds_number=analysis.reynolds_number,
        pressure_drop=analysis.pressure_drop,
        pumping_power=analysis.pumping_power,
        coolant_temperature_rise=analysis.coolant_temperature_rise,
        converged=best_result.success,
        message=best_result.message
    )
    
    if verbose:
        print(f"\nOptimization successful!")
        print(f"Optimal diameter: {result.optimal_diameter*1000:.2f} mm")
        print(f"Optimal spacing: {result.optimal_spacing*1000:.2f} mm")
        print(f"Optimal velocity: {result.optimal_velocity:.2f} m/s")
        print(f"Minimum max temperature: {result.min_temperature:.2f}°C")
        print(f"Heat transfer coefficient: {result.heat_transfer_coefficient/1000:.2f} kW/m²·K")
        print(f"Pressure drop: {result.pressure_drop/1e6:.3f} MPa")
        print(f"Pumping power: {result.pumping_power/1e3:.2f} kW")
        print(f"Coolant temp rise: {result.coolant_temperature_rise:.1f} K")
    
    return result

