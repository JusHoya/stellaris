"""
Material comparison example.

This example compares thermal performance of different materials
under the same operating conditions.
"""

import sys
import numpy as np
import pandas as pd
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from thermal.analysis.steady_state import analyze_steady_state
from thermal.utils.data_processing import compare_results
from thermal.utils.visualization import plot_heat_flux_sweep


def main():
    """Run material comparison example."""
    print("=" * 70)
    print("Material Comparison Example")
    print("=" * 70)
    
    # Analysis parameters
    heat_flux = 10e6  # 10 MW/m²
    coolant_temp = 300.0  # 300°C
    h = 11000.0  # 11 kW/m²·K
    thickness = 0.01  # 1 cm
    
    # Materials to compare
    materials = [
        ('tungsten_properties.json', 'tungsten', 'Tungsten'),
        ('steel_properties.json', 'ferritic_martensitic_steel', 'Ferritic-Martensitic Steel'),
        ('sic_composite_properties.json', 'sic_sic_composite', 'SiC/SiC Composite')
    ]
    
    print(f"\nComparing materials at {heat_flux/1e6:.1f} MW/m² heat flux...")
    
    results = []
    labels = []
    
    for material_file, material_name, display_name in materials:
        print(f"\n  Analyzing {display_name}...")
        try:
            result = analyze_steady_state(
                heat_flux=heat_flux,
                coolant_temp=coolant_temp,
                material_file=material_file,
                material_name=material_name,
                h=h,
                thickness=thickness,
                use_temp_dependent=True
            )
            
            results.append({
                'Material': display_name,
                'Max Temperature (°C)': result.max_temperature,
                'Back Surface Temp (°C)': result.back_surface_temp,
                'Temperature Drop (°C)': result.temperature_drop,
                'Converged': result.converged
            })
            labels.append(display_name)
            
            print(f"    Max temperature: {result.max_temperature:.2f}°C")
            
        except Exception as e:
            print(f"    ERROR: {e}")
            continue
    
    # Create comparison table
    print(f"\n" + "=" * 70)
    print("Material Comparison Results")
    print("=" * 70)
    
    df = pd.DataFrame(results)
    print(df.to_string(index=False))
    
    # Heat flux sweep for best material
    print(f"\nPerforming heat flux sweep for tungsten...")
    heat_fluxes = np.linspace(5e6, 15e6, 20)
    max_temps = []
    
    for q in heat_fluxes:
        result = analyze_steady_state(
            heat_flux=q,
            coolant_temp=coolant_temp,
            material_file='tungsten_properties.json',
            material_name='tungsten',
            h=h,
            thickness=thickness
        )
        max_temps.append(result.max_temperature)
    
    # Create visualization
    print(f"\nCreating visualization...")
    fig = plot_heat_flux_sweep(heat_fluxes, np.array(max_temps))
    
    # Save figure
    output_dir = Path(__file__).parent.parent.parent / 'results'
    output_dir.mkdir(exist_ok=True)
    fig.savefig(output_dir / 'material_comparison.png', dpi=300, bbox_inches='tight')
    print(f"  Saved to: {output_dir / 'material_comparison.png'}")
    
    print("\n" + "=" * 70)
    print("Comparison complete!")
    print("=" * 70)


if __name__ == '__main__':
    main()

