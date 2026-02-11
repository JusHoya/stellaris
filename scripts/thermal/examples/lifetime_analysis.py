"""
Integrated lifetime analysis example.

This example demonstrates combined thermal and neutron damage analysis
to predict material lifetime under fusion reactor conditions.
"""

import sys
import numpy as np
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from thermal.analysis.steady_state import analyze_steady_state
from thermal.analysis.neutron_damage import calculate_damage_history, predict_lifetime
from thermal.utils.visualization import plot_damage_history


def main():
    """Run integrated lifetime analysis example."""
    print("=" * 70)
    print("Integrated Lifetime Analysis Example")
    print("=" * 70)
    
    # Operating conditions
    heat_flux = 10e6  # 10 MW/m²
    coolant_temp = 300.0  # 300°C
    neutron_flux = 1e18  # n/m²·s (typical fusion reactor)
    h = 11000.0  # 11 kW/m²·K
    thickness = 0.01  # 1 cm
    
    print(f"\nOperating Conditions:")
    print(f"  Heat flux: {heat_flux/1e6:.1f} MW/m²")
    print(f"  Neutron flux: {neutron_flux:.2e} n/m²·s")
    print(f"  Coolant temperature: {coolant_temp:.1f}°C")
    
    # Initial thermal analysis (no damage)
    print(f"\nInitial thermal analysis (no damage)...")
    result_initial = analyze_steady_state(
        heat_flux=heat_flux,
        coolant_temp=coolant_temp,
        material_file='tungsten_properties.json',
        material_name='tungsten',
        h=h,
        thickness=thickness
    )
    
    print(f"  Initial max temperature: {result_initial.max_temperature:.2f}°C")
    
    # Predict lifetime
    print(f"\nPredicting material lifetime...")
    lifetime_seconds = predict_lifetime(neutron_flux, material='tungsten')
    lifetime_years = lifetime_seconds / (365.25 * 24 * 3600)
    print(f"  Predicted lifetime: {lifetime_years:.2f} years")
    
    # Calculate damage history over 5 years
    print(f"\nCalculating damage history over 5 years...")
    exposure_time = 5.0 * 365.25 * 24 * 3600  # 5 years in seconds
    damage_history = calculate_damage_history(
        neutron_flux=neutron_flux,
        total_time=exposure_time,
        material='tungsten',
        time_steps=100
    )
    
    # Find final damage state
    final_damage = damage_history[-1]
    print(f"\nFinal damage state (after 5 years):")
    print(f"  DPA: {final_damage.dpa:.2f}")
    print(f"  Thermal conductivity reduction: {final_damage.thermal_conductivity_reduction:.3f}")
    print(f"  Swelling: {final_damage.swelling_strain*100:.2f}%")
    print(f"  Embrittlement factor: {final_damage.embrittlement_factor:.3f}")
    
    # Estimate temperature increase due to damage
    # (Simplified: assumes thermal conductivity reduction directly affects temperature)
    k_reduction = final_damage.thermal_conductivity_reduction
    # Approximate: if k reduces by factor, temperature increases roughly by inverse
    estimated_temp_increase = result_initial.max_temperature * (1.0 / k_reduction - 1.0)
    estimated_final_temp = result_initial.max_temperature + estimated_temp_increase
    
    print(f"\nEstimated temperature increase due to damage:")
    print(f"  Initial: {result_initial.max_temperature:.2f}°C")
    print(f"  Estimated final: {estimated_final_temp:.2f}°C")
    print(f"  Increase: {estimated_temp_increase:.2f}°C")
    
    # Create visualization
    print(f"\nCreating visualization...")
    fig = plot_damage_history(damage_history)
    
    # Save figure
    output_dir = Path(__file__).parent.parent.parent / 'results'
    output_dir.mkdir(exist_ok=True)
    fig.savefig(output_dir / 'lifetime_analysis.png', dpi=300, bbox_inches='tight')
    print(f"  Saved to: {output_dir / 'lifetime_analysis.png'}")
    
    print("\n" + "=" * 70)
    print("Lifetime analysis complete!")
    print("=" * 70)


if __name__ == '__main__':
    main()

