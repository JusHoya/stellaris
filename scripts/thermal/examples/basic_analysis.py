"""
Basic thermal analysis example.

This example demonstrates simple steady-state thermal analysis
for a fusion reactor first wall.
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from thermal.analysis.steady_state import analyze_steady_state
from thermal.utils.visualization import plot_temperature_profile


def main():
    """Run basic thermal analysis example."""
    print("=" * 70)
    print("Basic Thermal Analysis Example")
    print("=" * 70)
    
    # Analysis parameters
    heat_flux = 10e6  # 10 MW/m²
    coolant_temp = 300.0  # 300°C
    h = 11000.0  # 11 kW/m²·K
    thickness = 0.01  # 1 cm
    
    print(f"\nAnalysis Parameters:")
    print(f"  Heat flux: {heat_flux/1e6:.1f} MW/m²")
    print(f"  Coolant temperature: {coolant_temp:.1f}°C")
    print(f"  Heat transfer coefficient: {h/1000:.1f} kW/m²·K")
    print(f"  Wall thickness: {thickness*1000:.1f} mm")
    
    # Run analysis with tungsten
    print(f"\nRunning analysis with tungsten...")
    result = analyze_steady_state(
        heat_flux=heat_flux,
        coolant_temp=coolant_temp,
        material_file='tungsten_properties.json',
        material_name='tungsten',
        h=h,
        thickness=thickness,
        use_temp_dependent=True
    )
    
    # Print results
    print(f"\nResults:")
    print(f"  Maximum temperature: {result.max_temperature:.2f}°C")
    print(f"  Back surface temperature: {result.back_surface_temp:.2f}°C")
    print(f"  Temperature drop: {result.temperature_drop:.2f}°C")
    print(f"  Converged: {result.converged}")
    if result.iterations > 0:
        print(f"  Iterations: {result.iterations}")
        print(f"  Final error: {result.final_error:.2e}")
    
    # Check against limits
    print(f"\nMaterial Limits:")
    if result.max_temperature > 2000:
        print(f"  WARNING: Maximum temperature ({result.max_temperature:.1f}°C) exceeds")
        print(f"           typical tungsten operating limit (2000°C)")
    else:
        print(f"  OK: Maximum temperature within operating limits")
    
    # Create visualization
    print(f"\nCreating visualization...")
    fig = plot_temperature_profile(result, thickness=thickness)
    
    # Save figure
    output_dir = Path(__file__).parent.parent.parent / 'results'
    output_dir.mkdir(exist_ok=True)
    fig.savefig(output_dir / 'basic_analysis_temperature_profile.png', dpi=300, bbox_inches='tight')
    print(f"  Saved to: {output_dir / 'basic_analysis_temperature_profile.png'}")
    
    print("\n" + "=" * 70)
    print("Analysis complete!")
    print("=" * 70)


if __name__ == '__main__':
    main()

