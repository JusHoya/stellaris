"""
Data processing utilities for thermal analysis results.

This module provides functions for statistical analysis, data export/import,
and result comparison.
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Union
from pathlib import Path

from ..analysis.steady_state import SteadyStateResult
from ..analysis.transient import TransientResult
from ..analysis.neutron_damage import NeutronDamageResult


def analyze_results(
    results: Union[List[SteadyStateResult], pd.DataFrame],
    output_name: str = 'max_temperature'
) -> Dict:
    """
    Perform statistical analysis on results.
    
    Args:
        results: List of SteadyStateResult objects or DataFrame
        output_name: Name of output variable to analyze
    
    Returns:
        Dictionary with statistics
    """
    if isinstance(results, pd.DataFrame):
        if output_name not in results.columns:
            raise ValueError(f"Column '{output_name}' not found in DataFrame")
        values = results[output_name].values
    else:
        values = np.array([getattr(r, output_name) for r in results])
    
    stats = {
        'mean': float(np.mean(values)),
        'std': float(np.std(values)),
        'min': float(np.min(values)),
        'max': float(np.max(values)),
        'median': float(np.median(values)),
        'q5': float(np.percentile(values, 5)),
        'q95': float(np.percentile(values, 95)),
        'q25': float(np.percentile(values, 25)),
        'q75': float(np.percentile(values, 75)),
    }
    
    # Additional statistics for temperature
    if 'temperature' in output_name.lower():
        stats['exceeds_2000C'] = int(np.sum(values > 2000))
        stats['exceeds_2000C_pct'] = float(np.mean(values > 2000) * 100)
        stats['exceeds_2500C'] = int(np.sum(values > 2500))
        stats['exceeds_2500C_pct'] = float(np.mean(values > 2500) * 100)
    
    return stats


def compare_results(
    results_list: List[Dict],
    labels: Optional[List[str]] = None
) -> pd.DataFrame:
    """
    Compare multiple analysis results.
    
    Args:
        results_list: List of result dictionaries or SteadyStateResult objects
        labels: Optional list of labels for each result
    
    Returns:
        DataFrame with comparison
    """
    if labels is None:
        labels = [f'Result {i+1}' for i in range(len(results_list))]
    
    comparison_data = []
    
    for i, result in enumerate(results_list):
        if isinstance(result, SteadyStateResult):
            row = {
                'Label': labels[i],
                'Max Temperature (°C)': result.max_temperature,
                'Back Surface Temp (°C)': result.back_surface_temp,
                'Temperature Drop (°C)': result.temperature_drop,
                'Converged': result.converged,
                'Iterations': result.iterations
            }
        elif isinstance(result, dict):
            row = {'Label': labels[i]}
            row.update(result)
        else:
            raise ValueError(f"Unsupported result type: {type(result)}")
        
        comparison_data.append(row)
    
    return pd.DataFrame(comparison_data)


def export_results(
    result: Union[SteadyStateResult, TransientResult, NeutronDamageResult],
    filename: Union[str, Path],
    format: str = 'csv'
):
    """
    Export analysis results to file.
    
    Args:
        result: Analysis result object
        filename: Output filename
        format: File format ('csv', 'json')
    """
    filename = Path(filename)
    
    if format == 'csv':
        if isinstance(result, SteadyStateResult):
            df = pd.DataFrame([result.to_dict()])
            # Flatten temperature profile
            df['temperature_profile'] = df['temperature_profile'].apply(lambda x: str(x))
            df.to_csv(filename, index=False)
        elif isinstance(result, TransientResult):
            # Export time series data
            df = pd.DataFrame({
                'time': result.time_points,
                'max_temperature': result.max_temperature_history,
                'back_surface_temp': result.back_surface_temp_history
            })
            df.to_csv(filename, index=False)
        elif isinstance(result, NeutronDamageResult):
            df = pd.DataFrame([result.to_dict()])
            df.to_csv(filename, index=False)
        else:
            raise ValueError(f"Unsupported result type: {type(result)}")
    
    elif format == 'json':
        import json
        with open(filename, 'w') as f:
            json.dump(result.to_dict(), f, indent=2)
    
    else:
        raise ValueError(f"Unsupported format: {format}")
    
    print(f"Results exported to {filename}")


def batch_analysis(
    heat_fluxes: np.ndarray,
    coolant_temps: np.ndarray,
    material_file: str,
    material_name: str,
    h: float = 7000.0,
    thickness: float = 0.01
) -> pd.DataFrame:
    """
    Run analysis for multiple heat flux and coolant temperature combinations.
    
    Args:
        heat_fluxes: Array of heat flux values (W/m²)
        coolant_temps: Array of coolant temperatures (°C)
        material_file: Path to material JSON file
        material_name: Name of material
        h: Heat transfer coefficient (W/m²·K)
        thickness: Wall thickness (m)
    
    Returns:
        DataFrame with all results
    """
    from ..analysis.steady_state import analyze_steady_state
    
    results = []
    for q in heat_fluxes:
        for T_c in coolant_temps:
            result = analyze_steady_state(
                heat_flux=q,
                coolant_temp=T_c,
                material_file=material_file,
                material_name=material_name,
                h=h,
                thickness=thickness
            )
            results.append({
                'heat_flux_MW_m2': q / 1e6,
                'coolant_temp_C': T_c,
                'max_temp_C': result.max_temperature,
                'back_temp_C': result.back_surface_temp,
                'temp_drop_C': result.temperature_drop
            })
    
    return pd.DataFrame(results)

