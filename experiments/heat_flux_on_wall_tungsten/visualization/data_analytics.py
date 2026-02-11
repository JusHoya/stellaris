"""
Data analytics and post-processing for thermal analysis.

This module provides statistical analysis, sensitivity studies,
and data processing functions.
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent / 'calculations' / 'python'))
from thermal_analysis import ThermalAnalysis


def sensitivity_analysis(base_heat_flux, base_coolant_temp, 
                        k_range, h_range, thickness_range):
    """
    Perform sensitivity analysis on material properties.
    
    Args:
        base_heat_flux: Base heat flux (W/m²)
        base_coolant_temp: Base coolant temperature (°C)
        k_range: Tuple (min, max, n_points) for thermal conductivity
        h_range: Tuple (min, max, n_points) for heat transfer coefficient
        thickness_range: Tuple (min, max, n_points) for thickness
    
    Returns:
        pandas DataFrame with sensitivity results
    """
    results = []
    
    k_values = np.linspace(k_range[0], k_range[1], k_range[2])
    h_values = np.linspace(h_range[0], h_range[1], h_range[2])
    thickness_values = np.linspace(thickness_range[0], thickness_range[1], thickness_range[2])
    
    for k in k_values:
        for h in h_values:
            for t in thickness_values:
                analyzer = ThermalAnalysis(k=k, h=h, thickness=t)
                result = analyzer.run_analysis(base_heat_flux, base_coolant_temp)
                
                results.append({
                    'k': k,
                    'h': h,
                    'thickness': t,
                    'max_temp': result.max_temperature,
                    'back_temp': result.back_surface_temp,
                    'temp_drop': result.temperature_drop
                })
    
    return pd.DataFrame(results)


def batch_analysis(heat_fluxes, coolant_temps, k=170.0, h=7000.0, thickness=0.01):
    """
    Run analysis for multiple heat flux and coolant temperature combinations.
    
    Args:
        heat_fluxes: Array of heat flux values (W/m²)
        coolant_temps: Array of coolant temperatures (°C)
        k, h, thickness: Material properties
    
    Returns:
        pandas DataFrame with all results
    """
    analyzer = ThermalAnalysis(k=k, h=h, thickness=thickness)
    
    results = []
    for q in heat_fluxes:
        for T_c in coolant_temps:
            result = analyzer.run_analysis(q, T_c)
            results.append({
                'heat_flux_MW_m2': q / 1e6,
                'coolant_temp_C': T_c,
                'max_temp_C': result.max_temperature,
                'back_temp_C': result.back_surface_temp,
                'temp_drop_C': result.temperature_drop
            })
    
    return pd.DataFrame(results)


def analyze_results(df):
    """
    Perform statistical analysis on results DataFrame.
    
    Args:
        df: DataFrame with analysis results
    
    Returns:
        Dictionary with statistics
    """
    stats = {
        'mean_max_temp': df['max_temp_C'].mean(),
        'std_max_temp': df['max_temp_C'].std(),
        'min_max_temp': df['max_temp_C'].min(),
        'max_max_temp': df['max_temp_C'].max(),
        'median_max_temp': df['max_temp_C'].median(),
        'exceeds_2000C': (df['max_temp_C'] > 2000).sum(),
        'exceeds_2000C_pct': (df['max_temp_C'] > 2000).sum() / len(df) * 100
    }
    
    return stats


if __name__ == "__main__":
    # Example: Sensitivity analysis
    print("Running sensitivity analysis...")
    
    df = sensitivity_analysis(
        base_heat_flux=10e6,
        base_coolant_temp=300,
        k_range=(100, 200, 5),
        h_range=(5000, 10000, 5),
        thickness_range=(0.005, 0.02, 5)
    )
    
    print("\nSensitivity Analysis Results:")
    print(df.describe())
    
    # Save to CSV
    output_path = Path(__file__).parent.parent / 'calculations' / 'results' / 'sensitivity_analysis.csv'
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)
    print(f"\nResults saved to {output_path}")