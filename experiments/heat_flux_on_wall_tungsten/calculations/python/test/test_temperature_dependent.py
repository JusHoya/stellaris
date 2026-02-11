"""Test temperature-dependent material properties"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import thermal_analysis_py
import numpy as np
import matplotlib.pyplot as plt

def test_temperature_dependent():
    """Test temperature-dependent thermal analysis"""
    
    print("=== Testing Temperature-Dependent Material Properties ===\n")
    
    # Create tungsten material with temperature-dependent properties
    material = thermal_analysis_py.MaterialProperties.tungsten()
    print(f"Material: {material.get_material_name()}")
    print(f"Temperature-dependent: {material.is_temperature_dependent()}\n")
    
    # Test thermal conductivity at different temperatures
    temps = [300, 500, 1000, 1500, 2000]  # Celsius
    print("Thermal Conductivity vs Temperature:")
    print("Temperature (°C) | k (W/m·K)")
    print("-" * 35)
    for T in temps:
        k = material.thermal_conductivity_celsius(T)
        print(f"{T:15.0f} | {k:10.2f}")
    
    # Create analyzer with temperature-dependent properties
    analyzer = thermal_analysis_py.ThermalAnalyzer(
        material, h=7000.0, thickness=0.01, use_temp_dependent=True
    )
    
    # Run analysis
    heat_flux = 10e6  # 10 MW/m²
    coolant_temp = 300.0  # °C
    
    print(f"\n=== Thermal Analysis ===")
    print(f"Heat flux: {heat_flux/1e6:.1f} MW/m²")
    print(f"Coolant temperature: {coolant_temp:.1f}°C\n")
    
    result = analyzer.analyze(heat_flux, coolant_temp)
    
    print(f"Results:")
    print(f"  Max temperature: {result.max_temperature:.2f}°C")
    print(f"  Back surface temp: {result.back_surface_temp:.2f}°C")
    print(f"  Temperature drop: {result.temperature_drop:.2f}°C")
    print(f"  Iterations: {result.iterations}")
    print(f"  Converged: {result.converged}")
    
    # Compare with constant property analysis
    print(f"\n=== Comparison with Constant Properties ===")
    analyzer_const = thermal_analysis_py.ThermalAnalyzer(
        k=170.0, h=7000.0, thickness=0.01
    )
    result_const = analyzer_const.analyze(heat_flux, coolant_temp)
    
    print(f"Constant k=170 W/m·K:")
    print(f"  Max temperature: {result_const.max_temperature:.2f}°C")
    print(f"  Back surface temp: {result_const.back_surface_temp:.2f}°C")
    print(f"  Temperature drop: {result_const.temperature_drop:.2f}°C")
    
    print(f"\nDifference:")
    print(f"  Max temp difference: {result.max_temperature - result_const.max_temperature:.2f}°C")
    print(f"  (Temperature-dependent gives {'higher' if result.max_temperature > result_const.max_temperature else 'lower'} temperature)")
    
    # Plot temperature profile comparison
    profile_td = np.array(result.temperature_profile)
    profile_const = np.array(result_const.temperature_profile)
    distance = np.linspace(0, 0.01, len(profile_td))
    
    plt.figure(figsize=(10, 6))
    plt.plot(distance * 1000, profile_td, 'b-', label='Temperature-dependent k(T)', linewidth=2)
    plt.plot(distance * 1000, profile_const, 'r--', label='Constant k=170 W/m·K', linewidth=2)
    plt.xlabel('Distance from back surface (mm)', fontsize=12)
    plt.ylabel('Temperature (°C)', fontsize=12)
    plt.title('Temperature Profile Comparison\n(Heat Flux: 10 MW/m², Coolant: 300°C)', fontsize=14)
    plt.legend(fontsize=11)
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    
    # Create results directory if it doesn't exist
    results_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'results')
    os.makedirs(results_dir, exist_ok=True)
    
    output_path = os.path.join(results_dir, 'temp_dependent_comparison.png')
    plt.savefig(output_path, dpi=150)
    print(f"\nPlot saved to: {output_path}")
    
    return result, result_const

if __name__ == "__main__":
    test_temperature_dependent()