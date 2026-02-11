"""Test Phase 4: Extended material properties (cp, rho)"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from thermal_analysis import MaterialLibrary
import thermal_analysis_py
import numpy as np
import matplotlib.pyplot as plt

def test_extended_properties():
    """Test extended material properties"""
    
    print("=== Phase 4: Extended Material Properties ===\n")
    
    # Load material with extended properties
    library = MaterialLibrary()
    tungsten = library.load_from_json('tungsten_properties.json', 'tungsten')
    
    print(f"Material: {tungsten.get_material_name()}")
    print(f"Has specific heat: {tungsten.has_specific_heat()}")
    print(f"Has density: {tungsten.has_density()}\n")
    
    # Test properties at different temperatures
    temps = [300, 500, 1000, 1500, 2000]  # Celsius
    print("Material Properties vs Temperature:")
    print("T (°C) | k (W/m·K) | cp (J/kg·K) | ρ (kg/m³) | α (m²/s)")
    print("-" * 65)
    
    for T_C in temps:
        T_K = T_C + 273.15
        k = tungsten.thermal_conductivity_celsius(T_C)
        cp = tungsten.specific_heat_celsius(T_C) if tungsten.has_specific_heat() else 0
        rho = tungsten.density_celsius(T_C) if tungsten.has_density() else 0
        alpha = tungsten.thermal_diffusivity_celsius(T_C) if (tungsten.has_specific_heat() and tungsten.has_density()) else 0
        
        print(f"{T_C:5.0f} | {k:9.2f} | {cp:10.2f} | {rho:9.1f} | {alpha:.2e}")
    
    # Plot property variations
    temps_plot = np.linspace(300, 2000, 100)
    k_vals = [tungsten.thermal_conductivity_celsius(T) for T in temps_plot]
    cp_vals = [tungsten.specific_heat_celsius(T) for T in temps_plot] if tungsten.has_specific_heat() else None
    rho_vals = [tungsten.density_celsius(T) for T in temps_plot] if tungsten.has_density() else None
    alpha_vals = [tungsten.thermal_diffusivity_celsius(T) for T in temps_plot] if (tungsten.has_specific_heat() and tungsten.has_density()) else None
    
    fig, axes = plt.subplots(2, 2, figsize=(12, 10))
    
    # Thermal conductivity
    axes[0, 0].plot(temps_plot, k_vals, 'b-', linewidth=2)
    axes[0, 0].set_xlabel('Temperature (°C)')
    axes[0, 0].set_ylabel('Thermal Conductivity (W/m·K)')
    axes[0, 0].set_title('Thermal Conductivity vs Temperature')
    axes[0, 0].grid(True, alpha=0.3)
    
    # Specific heat
    if cp_vals:
        axes[0, 1].plot(temps_plot, cp_vals, 'r-', linewidth=2)
        axes[0, 1].set_xlabel('Temperature (°C)')
        axes[0, 1].set_ylabel('Specific Heat (J/kg·K)')
        axes[0, 1].set_title('Specific Heat Capacity vs Temperature')
        axes[0, 1].grid(True, alpha=0.3)
    
    # Density
    if rho_vals:
        axes[1, 0].plot(temps_plot, rho_vals, 'g-', linewidth=2)
        axes[1, 0].set_xlabel('Temperature (°C)')
        axes[1, 0].set_ylabel('Density (kg/m³)')
        axes[1, 0].set_title('Density vs Temperature')
        axes[1, 0].grid(True, alpha=0.3)
    
    # Thermal diffusivity
    if alpha_vals:
        axes[1, 1].plot(temps_plot, alpha_vals, 'm-', linewidth=2)
        axes[1, 1].set_xlabel('Temperature (°C)')
        axes[1, 1].set_ylabel('Thermal Diffusivity (m²/s)')
        axes[1, 1].set_title('Thermal Diffusivity vs Temperature')
        axes[1, 1].grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    results_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'results')
    os.makedirs(results_dir, exist_ok=True)
    output_path = os.path.join(results_dir, 'phase4_extended_properties.png')
    plt.savefig(output_path, dpi=150)
    print(f"\nProperty plots saved to: {output_path}")
    
    return tungsten

if __name__ == "__main__":
    test_extended_properties()