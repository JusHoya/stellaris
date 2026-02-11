"""
Visualization utilities for thermal analysis results.

This module provides plotting functions for temperature profiles, damage history,
optimization results, and other thermal analysis outputs.
"""

import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
from typing import Optional, List, Union

from ..analysis.steady_state import SteadyStateResult
from ..analysis.transient import TransientResult
from ..analysis.neutron_damage import NeutronDamageResult
from ..analysis.cooling_optimization import CoolingOptimizationResult


def plot_temperature_profile(
    result: SteadyStateResult,
    thickness: float = 0.01,
    save_path: Optional[Union[str, Path]] = None,
    figsize: tuple = (10, 6)
) -> plt.Figure:
    """
    Plot temperature profile through the wall.
    
    Args:
        result: SteadyStateResult from analysis
        thickness: Wall thickness (m)
        save_path: Optional path to save figure
        figsize: Figure size
    
    Returns:
        matplotlib Figure object
    """
    # Create distance array
    distances = np.linspace(0, thickness, len(result.temperature_profile))
    
    # Create figure
    fig, ax = plt.subplots(figsize=figsize)
    
    ax.plot(distances * 1000, result.temperature_profile, 'b-', linewidth=2, 
            label='Temperature Profile')
    ax.axhline(y=result.max_temperature, color='r', linestyle='--', 
               label=f'Max Temp: {result.max_temperature:.1f}°C')
    ax.axhline(y=result.back_surface_temp, color='g', linestyle='--', 
               label=f'Back Surface: {result.back_surface_temp:.1f}°C')
    
    ax.set_xlabel('Distance from Back Surface (mm)', fontsize=12)
    ax.set_ylabel('Temperature (°C)', fontsize=12)
    ax.set_title('Temperature Profile Through First Wall', fontsize=14)
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=10)
    
    plt.tight_layout()
    
    if save_path:
        save_path = Path(save_path)
        save_path.parent.mkdir(parents=True, exist_ok=True)
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"Figure saved to {save_path}")
    
    return fig


def plot_transient_history(
    result: TransientResult,
    save_path: Optional[Union[str, Path]] = None,
    figsize: tuple = (12, 8)
) -> plt.Figure:
    """
    Plot transient temperature history.
    
    Args:
        result: TransientResult from analysis
        save_path: Optional path to save figure
        figsize: Figure size
    
    Returns:
        matplotlib Figure object
    """
    fig, axes = plt.subplots(2, 1, figsize=figsize, sharex=True)
    
    # Plot max temperature history
    axes[0].plot(result.time_points, result.max_temperature_history, 'r-', linewidth=2, label='Max Temperature')
    axes[0].plot(result.time_points, result.back_surface_temp_history, 'b-', linewidth=2, label='Back Surface')
    axes[0].set_ylabel('Temperature (°C)', fontsize=12)
    axes[0].set_title('Temperature History', fontsize=14)
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)
    
    # Plot temperature profiles at selected times
    axes[1].set_xlabel('Time (s)', fontsize=12)
    axes[1].set_ylabel('Temperature (°C)', fontsize=12)
    axes[1].set_title('Temperature Profiles at Selected Times', fontsize=14)
    
    # Select a few time points to plot profiles
    n_profiles = min(5, len(result.temperature_history))
    time_indices = np.linspace(0, len(result.temperature_history) - 1, n_profiles, dtype=int)
    
    for idx in time_indices:
        profile = result.temperature_history[idx]
        time = result.time_points[idx]
        distances = np.linspace(0, 1, len(profile))  # Normalized distance
        axes[1].plot(distances, profile, label=f't = {time:.1f} s', linewidth=2)
    
    axes[1].legend()
    axes[1].grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    if save_path:
        save_path = Path(save_path)
        save_path.parent.mkdir(parents=True, exist_ok=True)
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"Figure saved to {save_path}")
    
    return fig


def plot_damage_history(
    damage_results: List[NeutronDamageResult],
    save_path: Optional[Union[str, Path]] = None,
    figsize: tuple = (12, 8)
) -> plt.Figure:
    """
    Plot neutron damage history over time.
    
    Args:
        damage_results: List of NeutronDamageResult objects
        save_path: Optional path to save figure
        figsize: Figure size
    
    Returns:
        matplotlib Figure object
    """
    times = np.array([r.exposure_time for r in damage_results])
    dpa_values = np.array([r.dpa for r in damage_results])
    k_reduction = np.array([r.thermal_conductivity_reduction for r in damage_results])
    swelling = np.array([r.swelling_strain * 100 for r in damage_results])  # Convert to %
    
    fig, axes = plt.subplots(2, 2, figsize=figsize)
    
    # DPA vs time
    axes[0, 0].plot(times / (365.25 * 24 * 3600), dpa_values, 'b-', linewidth=2)
    axes[0, 0].set_xlabel('Time (years)', fontsize=11)
    axes[0, 0].set_ylabel('DPA', fontsize=11)
    axes[0, 0].set_title('Displacement per Atom', fontsize=12)
    axes[0, 0].grid(True, alpha=0.3)
    
    # Thermal conductivity reduction
    axes[0, 1].plot(times / (365.25 * 24 * 3600), k_reduction, 'r-', linewidth=2)
    axes[0, 1].set_xlabel('Time (years)', fontsize=11)
    axes[0, 1].set_ylabel('k/k₀', fontsize=11)
    axes[0, 1].set_title('Thermal Conductivity Reduction', fontsize=12)
    axes[0, 1].grid(True, alpha=0.3)
    
    # Swelling
    axes[1, 0].plot(times / (365.25 * 24 * 3600), swelling, 'g-', linewidth=2)
    axes[1, 0].set_xlabel('Time (years)', fontsize=11)
    axes[1, 0].set_ylabel('Swelling (%)', fontsize=11)
    axes[1, 0].set_title('Material Swelling', fontsize=12)
    axes[1, 0].grid(True, alpha=0.3)
    
    # Embrittlement
    embrittlement = np.array([r.embrittlement_factor for r in damage_results])
    axes[1, 1].plot(times / (365.25 * 24 * 3600), embrittlement, 'm-', linewidth=2)
    axes[1, 1].set_xlabel('Time (years)', fontsize=11)
    axes[1, 1].set_ylabel('Embrittlement Factor', fontsize=11)
    axes[1, 1].set_title('Material Embrittlement', fontsize=12)
    axes[1, 1].grid(True, alpha=0.3)
    
    plt.suptitle('Neutron Damage Evolution', fontsize=14, fontweight='bold')
    plt.tight_layout()
    
    if save_path:
        save_path = Path(save_path)
        save_path.parent.mkdir(parents=True, exist_ok=True)
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"Figure saved to {save_path}")
    
    return fig


def plot_optimization_results(
    result: CoolingOptimizationResult,
    save_path: Optional[Union[str, Path]] = None,
    figsize: tuple = (10, 6)
) -> plt.Figure:
    """
    Plot cooling channel optimization results.
    
    Args:
        result: CoolingOptimizationResult from optimization
        save_path: Optional path to save figure
        figsize: Figure size
    
    Returns:
        matplotlib Figure object
    """
    fig, ax = plt.subplots(figsize=figsize)
    
    # Create a summary visualization
    categories = ['Diameter\n(mm)', 'Spacing\n(mm)', 'Velocity\n(m/s)', 
                  'h\n(kW/m²·K)', 'ΔP\n(MPa)', 'P_pump\n(kW)', 'ΔT\n(K)']
    values = [
        result.optimal_diameter * 1000,
        result.optimal_spacing * 1000,
        result.optimal_velocity,
        result.heat_transfer_coefficient / 1000,
        result.pressure_drop / 1e6,
        result.pumping_power / 1e3,
        result.coolant_temperature_rise
    ]
    
    bars = ax.bar(categories, values, alpha=0.7, color='steelblue')
    ax.set_ylabel('Value', fontsize=12)
    ax.set_title(f'Optimal Cooling Channel Design\nMin Temperature: {result.min_temperature:.1f}°C', 
                 fontsize=14)
    ax.grid(True, alpha=0.3, axis='y')
    
    # Add value labels on bars
    for bar, val in zip(bars, values):
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
                f'{val:.2f}',
                ha='center', va='bottom', fontsize=9)
    
    plt.tight_layout()
    
    if save_path:
        save_path = Path(save_path)
        save_path.parent.mkdir(parents=True, exist_ok=True)
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"Figure saved to {save_path}")
    
    return fig


def plot_heat_flux_sweep(
    heat_fluxes: np.ndarray,
    max_temperatures: np.ndarray,
    save_path: Optional[Union[str, Path]] = None,
    figsize: tuple = (10, 6)
) -> plt.Figure:
    """
    Plot maximum temperature vs heat flux.
    
    Args:
        heat_fluxes: Array of heat flux values (W/m²)
        max_temperatures: Array of corresponding max temperatures (°C)
        save_path: Optional path to save figure
        figsize: Figure size
    
    Returns:
        matplotlib Figure object
    """
    fig, ax = plt.subplots(figsize=figsize)
    
    ax.plot(heat_fluxes / 1e6, max_temperatures, 'b-o', linewidth=2, markersize=6)
    ax.axhline(y=2000, color='r', linestyle='--', 
               label='Typical Tungsten Limit (2000°C)')
    
    ax.set_xlabel('Heat Flux (MW/m²)', fontsize=12)
    ax.set_ylabel('Maximum Temperature (°C)', fontsize=12)
    ax.set_title('Maximum Temperature vs Heat Flux', fontsize=14)
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=10)
    
    plt.tight_layout()
    
    if save_path:
        save_path = Path(save_path)
        save_path.parent.mkdir(parents=True, exist_ok=True)
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"Figure saved to {save_path}")
    
    return fig

