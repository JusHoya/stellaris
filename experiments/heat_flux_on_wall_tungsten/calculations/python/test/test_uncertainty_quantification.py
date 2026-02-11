"""
Test script for Uncertainty Quantification framework.

This script demonstrates:
1. Monte Carlo simulation with uncertain parameters
2. Statistical analysis of outputs
3. Global sensitivity analysis (Sobol indices)
4. Comprehensive visualization
"""

import sys
import os
import numpy as np
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from uncertainty_quantification import UncertaintyQuantification

# Set up paths
base_dir = Path(__file__).parent.parent.parent.parent
material_file = base_dir / 'data' / 'input' / 'materials' / 'tungsten_properties.json'
results_dir = base_dir / 'calculations' / 'results'

def main():
    print("="*70)
    print("UNCERTAINTY QUANTIFICATION FOR FUSION REACTOR THERMAL ANALYSIS")
    print("="*70)
    
    # Initialize UQ framework with temperature-dependent material
    print("\n1. Initializing UQ framework...")
    uq = UncertaintyQuantification(
        material_file=str(material_file),
        material_name='tungsten',
        use_temp_dependent=True
    )
    
    # Set default uncertainty distributions (using literature-feasible parameters)
    print("\n2. Setting uncertainty distributions...")
    uq.set_default_uncertainties(
        heat_flux_mean=10e6,      # 10 MW/m²
        heat_flux_std_pct=7.5,    # 7.5% uncertainty
        h_mean=11000.0,           # 11 kW/m²·K (literature-feasible for He at 8 MPa)
        h_std_pct=15.0,           # 15% uncertainty
        thickness_mean=0.01,      # 1 cm
        thickness_std_pct=3.0,    # 3% uncertainty (manufacturing)
        coolant_temp_mean=300.0,  # 300°C
        coolant_temp_std_pct=5.0  # 5% uncertainty
    )
    
    # Run Monte Carlo simulation
    print("\n3. Running Monte Carlo simulation...")
    mc_results = uq.monte_carlo_simulation(n_samples=1000, random_seed=42)
    
    # Compute statistics
    print("\n4. Computing statistics...")
    stats = uq.compute_statistics()
    
    # Print summary
    uq.print_summary()
    
    # Run Sobol sensitivity analysis
    print("\n5. Running Sobol sensitivity analysis...")
    try:
        sobol_results = uq.sobol_sensitivity_analysis(n_samples=512)
        print("Sobol analysis completed successfully.")
    except ImportError:
        print("SALib not available. Skipping Sobol analysis.")
        print("Install with: pip install SALib")
    
    # Create visualizations
    print("\n6. Creating visualizations...")
    fig = uq.plot_uncertainty_propagation(output_dir=str(results_dir))
    
    # Save results
    print("\n7. Saving results...")
    uq.save_results(str(results_dir / 'uncertainty_quantification_results.csv'))
    
    print("\n" + "="*70)
    print("UNCERTAINTY QUANTIFICATION COMPLETE")
    print("="*70)
    print(f"\nResults saved to: {results_dir}")
    print(f"  - uncertainty_quantification.png")
    print(f"  - uncertainty_quantification_results.csv")
    
    # Additional analysis: Compare deterministic vs probabilistic
    print("\n8. Comparing deterministic vs probabilistic results...")
    # Create deterministic analyzer with UQ mean parameters for fair comparison
    from thermal_analysis import ThermalAnalysis, MaterialLibrary
    library = MaterialLibrary()
    material = library.load_from_json(str(material_file), 'tungsten')
    deterministic_analyzer = ThermalAnalysis(
        material=material,
        h=11000.0,  # UQ mean h
        thickness=0.01,  # UQ mean thickness
        use_temp_dependent=True
    )
    deterministic_result = deterministic_analyzer.run_analysis(heat_flux=10e6, coolant_temp=300.0)
    print(f"\nDeterministic (nominal, h=11 kW/m²·K) max temperature: {deterministic_result.max_temperature:.2f} °C")
    print(f"Probabilistic mean max temperature: {stats['max_temperature']['mean']:.2f} °C")
    print(f"Difference: {stats['max_temperature']['mean'] - deterministic_result.max_temperature:.2f} °C")
    print(f"95% confidence interval: [{stats['max_temperature']['q5']:.2f}, {stats['max_temperature']['q95']:.2f}] °C")
    
    return uq, mc_results, stats

if __name__ == "__main__":
    uq, results, statistics = main()