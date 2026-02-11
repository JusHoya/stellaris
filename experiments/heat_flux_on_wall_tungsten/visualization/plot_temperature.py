"""
Visualization scripts for thermal analysis results.

This module provides plotting and visualization functions for
temperature profiles and analysis results.
"""

import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
import sys

# Add parent directory to path to import thermal_analysis
sys.path.insert(0, str(Path(__file__).parent.parent / 'calculations' / 'python'))

from thermal_analysis import ThermalAnalysis


def plot_temperature_profile(heat_flux, coolant_temp, k=170.0, h=7000.0, 
                            thickness=0.01, save_path=None):
    """
    Plot temperature profile through the wall.
    
    Args:
        heat_flux: Heat flux in W/m²
        coolant_temp: Coolant temperature in °C
        k: Thermal conductivity (W/m·K)
        h: Heat transfer coefficient (W/m²·K)
        thickness: Wall thickness (m)
        save_path: Optional path to save figure
    
    Returns:
        matplotlib figure object
    """
    analyzer = ThermalAnalysis(k=k, h=h, thickness=thickness)
    result = analyzer.run_analysis(heat_flux, coolant_temp)
    
    # Create distance array
    distances = np.linspace(0, thickness, len(result.temperature_profile))
    
    # Create figure
    fig, ax = plt.subplots(figsize=(10, 6))
    
    ax.plot(distances * 1000, result.temperature_profile, 'b-', linewidth=2, 
            label='Temperature Profile')
    ax.axhline(y=result.max_temperature, color='r', linestyle='--', 
               label=f'Max Temp: {result.max_temperature:.1f}°C')
    ax.axhline(y=result.back_surface_temp, color='g', linestyle='--', 
               label=f'Back Surface: {result.back_surface_temp:.1f}°C')
    
    ax.set_xlabel('Distance from Back Surface (mm)', fontsize=12)
    ax.set_ylabel('Temperature (°C)', fontsize=12)
    ax.set_title(f'Temperature Profile Through First Wall\n'
                 f'Heat Flux: {heat_flux/1e6:.1f} MW/m², '
                 f'Coolant Temp: {coolant_temp:.1f}°C', fontsize=14)
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=10)
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"Figure saved to {save_path}")
    
    return fig


def plot_heat_flux_sweep(coolant_temp, heat_fluxes, k=170.0, h=7000.0, 
                         thickness=0.01, save_path=None):
    """
    Plot maximum temperature vs heat flux.
    
    Args:
        coolant_temp: Coolant temperature in °C
        heat_fluxes: Array of heat flux values (W/m²)
        k: Thermal conductivity (W/m·K)
        h: Heat transfer coefficient (W/m²·K)
        thickness: Wall thickness (m)
        save_path: Optional path to save figure
    
    Returns:
        matplotlib figure object
    """
    analyzer = ThermalAnalysis(k=k, h=h, thickness=thickness)
    
    max_temps = []
    for q in heat_fluxes:
        result = analyzer.run_analysis(q, coolant_temp)
        max_temps.append(result.max_temperature)
    
    fig, ax = plt.subplots(figsize=(10, 6))
    
    ax.plot(np.array(heat_fluxes) / 1e6, max_temps, 'b-o', linewidth=2, markersize=6)
    ax.axhline(y=2000, color='r', linestyle='--', 
               label='Typical Tungsten Limit (2000°C)')
    
    ax.set_xlabel('Heat Flux (MW/m²)', fontsize=12)
    ax.set_ylabel('Maximum Temperature (°C)', fontsize=12)
    ax.set_title(f'Maximum Temperature vs Heat Flux\n'
                 f'Coolant Temperature: {coolant_temp:.1f}°C', fontsize=14)
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=10)
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"Figure saved to {save_path}")
    
    return fig


if __name__ == "__main__":
    # Example usage
    print("Running thermal analysis visualization...")
    
    # Standard conditions
    heat_flux = 10e6  # 10 MW/m²
    coolant_temp = 300  # 300°C
    
    # Plot temperature profile
    fig1 = plot_temperature_profile(heat_flux, coolant_temp, 
                                   save_path='../calculations/results/temp_profile.png')
    
    # Plot heat flux sweep
    heat_fluxes = np.linspace(1e6, 15e6, 20)  # 1 to 15 MW/m²
    fig2 = plot_heat_flux_sweep(coolant_temp, heat_fluxes,
                               save_path='../calculations/results/heat_flux_sweep.png')
    
    plt.show()