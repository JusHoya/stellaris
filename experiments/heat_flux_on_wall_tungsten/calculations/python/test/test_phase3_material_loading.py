"""Test Phase 3: Material loading from files"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from thermal_analysis import ThermalAnalysis, MaterialLibrary
import numpy as np
import matplotlib.pyplot as plt

def test_material_loading():
    """Test loading materials from JSON files"""
    
    print("=== Phase 3: Material Loading from Files ===\n")
    
    # Create material library
    library = MaterialLibrary()
    
    # Load tungsten
    print("Loading materials from files...")
    tungsten = library.load_from_json('tungsten_properties.json', 'tungsten')
    print(f"  ✓ Loaded: {tungsten.get_material_name()}")
    print(f"    Temperature range: {tungsten.get_min_temperature():.0f} - {tungsten.get_max_temperature():.0f} K")
    
    # Try loading steel if file exists
    try:
        steel = library.load_from_json('steel_properties.json', 'ferritic_martensitic_steel')
        print(f"  ✓ Loaded: {steel.get_material_name()}")
        print(f"    Temperature range: {steel.get_min_temperature():.0f} - {steel.get_max_temperature():.0f} K")
    except FileNotFoundError:
        print("  ⚠ Steel properties file not found (optional)")
        steel = None
    
    # Test temperature validation
    print(f"\n=== Temperature Range Validation ===")
    test_temps = [200, 500, 1000, 1500, 2000, 3000]  # Kelvin
    
    print("Tungsten validation:")
    for T in test_temps:
        is_valid = tungsten.is_temperature_valid(T)
        warning = tungsten.get_temperature_warning(T)
        status = "✓" if is_valid else "✗"
        print(f"  {status} {T:4.0f} K: {warning if warning else 'Valid'}")
    
    # Compare materials
    print(f"\n=== Material Comparison ===")
    print("Thermal Conductivity Comparison (at 500°C = 773 K):")
    print(f"  Tungsten: {tungsten.thermal_conductivity(773):.2f} W/m·K")
    if steel:
        print(f"  Steel:    {steel.thermal_conductivity(773):.2f} W/m·K")
    
    # Run analysis with loaded material
    print(f"\n=== Analysis with Loaded Material ===")
    analyzer = ThermalAnalysis.create_from_material_file(
        'tungsten_properties.json', 
        material_name='tungsten',
        use_temp_dependent=True
    )
    
    result = analyzer.run_analysis(heat_flux=10e6, coolant_temp=300)
    
    print(f"Results with loaded tungsten:")
    print(f"  Max temperature: {result.max_temperature:.2f}°C")
    print(f"  Back surface temp: {result.back_surface_temp:.2f}°C")
    print(f"  Temperature drop: {result.temperature_drop:.2f}°C")
    print(f"  Converged: {result.converged}")
    
    # Plot comparison if multiple materials available
    if steel:
        print(f"\n=== Multi-Material Comparison ===")
        
        analyzer_steel = ThermalAnalysis(material=steel, use_temp_dependent=True)
        result_steel = analyzer_steel.run_analysis(heat_flux=10e6, coolant_temp=300)
        
        plt.figure(figsize=(12, 5))
        
        # Plot 1: Temperature profiles
        plt.subplot(1, 2, 1)
        distance = np.linspace(0, 0.01, len(result.temperature_profile)) * 1000
        plt.plot(distance, result.temperature_profile, 'b-', linewidth=2, label='Tungsten')
        plt.plot(distance, result_steel.temperature_profile, 'r--', linewidth=2, label='Steel')
        plt.xlabel('Distance from back surface (mm)', fontsize=12)
        plt.ylabel('Temperature (°C)', fontsize=12)
        plt.title('Temperature Profile Comparison', fontsize=14)
        plt.legend()
        plt.grid(True, alpha=0.3)
        
        # Plot 2: Thermal conductivity vs temperature
        plt.subplot(1, 2, 2)
        temps = np.linspace(300, 1500, 100)
        k_tungsten = [tungsten.thermal_conductivity(T) for T in temps]
        k_steel = [steel.thermal_conductivity(T) for T in temps]
        plt.plot(temps, k_tungsten, 'b-', linewidth=2, label='Tungsten')
        plt.plot(temps, k_steel, 'r--', linewidth=2, label='Steel')
        plt.xlabel('Temperature (K)', fontsize=12)
        plt.ylabel('Thermal Conductivity (W/m·K)', fontsize=12)
        plt.title('Material Properties Comparison', fontsize=14)
        plt.legend()
        plt.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        results_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'results')
        os.makedirs(results_dir, exist_ok=True)
        output_path = os.path.join(results_dir, 'phase3_material_comparison.png')
        plt.savefig(output_path, dpi=150)
        print(f"\nComparison plot saved to: {output_path}")
    
    # Test metadata
    print(f"\n=== Material Metadata ===")
    metadata = library.get_material_metadata('tungsten')
    if metadata:
        print(f"Source file: {metadata.get('source_file', 'N/A')}")
        print(f"Notes: {metadata.get('notes', 'N/A')}")
        print(f"Reference: {metadata.get('reference', 'N/A')}")
    
    return library, result

if __name__ == "__main__":
    test_material_loading()

