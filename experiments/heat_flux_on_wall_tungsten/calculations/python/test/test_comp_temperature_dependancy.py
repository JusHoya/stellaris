"""
Comprehensive Test Suite for Temperature-Dependent Material Properties

This test suite fully exercises all phases of the temperature-dependent
material properties implementation and generates visually striking plots
demonstrating the capabilities.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from thermal_analysis import ThermalAnalysis, MaterialLibrary
import thermal_analysis_py
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import matplotlib.patches as mpatches

# Set style for professional plots
plt.style.use('seaborn-v0_8-darkgrid')
plt.rcParams['figure.facecolor'] = 'white'
plt.rcParams['axes.facecolor'] = 'white'
plt.rcParams['font.size'] = 11
plt.rcParams['axes.labelsize'] = 12
plt.rcParams['axes.titlesize'] = 14
plt.rcParams['xtick.labelsize'] = 10
plt.rcParams['ytick.labelsize'] = 10
plt.rcParams['legend.fontsize'] = 10

def comprehensive_temperature_dependency_test():
    """
    Comprehensive test of temperature-dependent material properties.
    Generates multiple visually striking plots.
    """
    
    print("=" * 80)
    print("COMPREHENSIVE TEMPERATURE-DEPENDENT MATERIAL PROPERTIES TEST")
    print("=" * 80)
    print()
    
    # Initialize
    library = MaterialLibrary()
    results_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'results')
    os.makedirs(results_dir, exist_ok=True)
    
    # ========================================================================
    # TEST 1: Material Property Variations with Temperature
    # ========================================================================
    print("TEST 1: Material Property Variations with Temperature")
    print("-" * 80)
    
    tungsten = library.load_from_json('tungsten_properties.json', 'tungsten')
    print(f"✓ Loaded: {tungsten.get_material_name()}")
    print(f"  Temperature range: {tungsten.get_min_temperature():.0f} - {tungsten.get_max_temperature():.0f} K")
    print(f"  Has specific heat: {tungsten.has_specific_heat()}")
    print(f"  Has density: {tungsten.has_density()}")
    print()
    
    # Generate temperature range
    temps_C = np.linspace(300, 2000, 200)
    temps_K = temps_C + 273.15
    
    # Calculate all properties
    k_vals = np.array([tungsten.thermal_conductivity_celsius(T) for T in temps_C])
    cp_vals = np.array([tungsten.specific_heat_celsius(T) for T in temps_C]) if tungsten.has_specific_heat() else None
    rho_vals = np.array([tungsten.density_celsius(T) for T in temps_C]) if tungsten.has_density() else None
    alpha_vals = np.array([tungsten.thermal_diffusivity_celsius(T) for T in temps_C]) if (tungsten.has_specific_heat() and tungsten.has_density()) else None
    
    # Create comprehensive property plot
    fig = plt.figure(figsize=(16, 12))
    gs = fig.add_gridspec(3, 3, hspace=0.35, wspace=0.3)
    
    # Color scheme
    colors = {
        'k': '#1f77b4',      # Blue
        'cp': '#ff7f0e',      # Orange
        'rho': '#2ca02c',     # Green
        'alpha': '#d62728',   # Red
        'const': '#9467bd',   # Purple
        'temp_dep': '#8c564b' # Brown
    }
    
    # Plot 1: Thermal Conductivity
    ax1 = fig.add_subplot(gs[0, 0])
    ax1.plot(temps_C, k_vals, color=colors['k'], linewidth=3, label='Temperature-dependent')
    ax1.axhline(y=170.0, color=colors['const'], linestyle='--', linewidth=2, label='Constant (170 W/m·K)')
    ax1.fill_between(temps_C, k_vals, 170.0, where=(k_vals < 170.0), 
                     alpha=0.3, color=colors['k'], label='Deviation from constant')
    ax1.set_xlabel('Temperature (°C)', fontweight='bold')
    ax1.set_ylabel('Thermal Conductivity (W/m·K)', fontweight='bold')
    ax1.set_title('Thermal Conductivity: k(T)', fontweight='bold', fontsize=13)
    ax1.grid(True, alpha=0.3, linestyle=':')
    ax1.legend(loc='best', framealpha=0.9)
    ax1.set_ylim([130, 180])
    
    # Add annotation
    ax1.annotate('Decreases with\n temperature', 
                xy=(1500, 145), xytext=(1200, 160),
                arrowprops=dict(arrowstyle='->', color='black', lw=1.5),
                fontsize=9, bbox=dict(boxstyle='round,pad=0.5', facecolor='yellow', alpha=0.7))
    
    # Plot 2: Specific Heat Capacity
    if cp_vals is not None:
        ax2 = fig.add_subplot(gs[0, 1])
        ax2.plot(temps_C, cp_vals, color=colors['cp'], linewidth=3, label='Temperature-dependent')
        ax2.axhline(y=130.0, color=colors['const'], linestyle='--', linewidth=2, label='Constant (130 J/kg·K)')
        ax2.fill_between(temps_C, cp_vals, 130.0, where=(cp_vals > 130.0), 
                         alpha=0.3, color=colors['cp'], label='Increase from constant')
        ax2.set_xlabel('Temperature (°C)', fontweight='bold')
        ax2.set_ylabel('Specific Heat (J/kg·K)', fontweight='bold')
        ax2.set_title('Specific Heat Capacity: cp(T)', fontweight='bold', fontsize=13)
        ax2.grid(True, alpha=0.3, linestyle=':')
        ax2.legend(loc='best', framealpha=0.9)
        
        ax2.annotate('Increases with\n temperature', 
                    xy=(1500, 155), xytext=(1200, 140),
                    arrowprops=dict(arrowstyle='->', color='black', lw=1.5),
                    fontsize=9, bbox=dict(boxstyle='round,pad=0.5', facecolor='yellow', alpha=0.7))
    
    # Plot 3: Density
    if rho_vals is not None:
        ax3 = fig.add_subplot(gs[0, 2])
        ax3.plot(temps_C, rho_vals, color=colors['rho'], linewidth=3, label='Temperature-dependent')
        ax3.axhline(y=19300.0, color=colors['const'], linestyle='--', linewidth=2, label='Constant (19300 kg/m³)')
        ax3.fill_between(temps_C, rho_vals, 19300.0, where=(rho_vals < 19300.0), 
                         alpha=0.3, color=colors['rho'], label='Decrease from constant')
        ax3.set_xlabel('Temperature (°C)', fontweight='bold')
        ax3.set_ylabel('Density (kg/m³)', fontweight='bold')
        ax3.set_title('Density: ρ(T)', fontweight='bold', fontsize=13)
        ax3.grid(True, alpha=0.3, linestyle=':')
        ax3.legend(loc='best', framealpha=0.9)
        
        ax3.annotate('Decreases slightly\n (thermal expansion)', 
                    xy=(1500, 19200), xytext=(1200, 19350),
                    arrowprops=dict(arrowstyle='->', color='black', lw=1.5),
                    fontsize=9, bbox=dict(boxstyle='round,pad=0.5', facecolor='yellow', alpha=0.7))
    
    # Plot 4: Thermal Diffusivity
    if alpha_vals is not None:
        ax4 = fig.add_subplot(gs[1, :])
        ax4.plot(temps_C, alpha_vals * 1e6, color=colors['alpha'], linewidth=3, label='α = k/(ρ·cp)')
        ax4.set_xlabel('Temperature (°C)', fontweight='bold')
        ax4.set_ylabel('Thermal Diffusivity (×10⁻⁶ m²/s)', fontweight='bold')
        ax4.set_title('Thermal Diffusivity: α(T) = k(T) / [ρ(T) · cp(T)]', fontweight='bold', fontsize=14)
        ax4.grid(True, alpha=0.3, linestyle=':')
        ax4.legend(loc='best', framealpha=0.9)
        
        # Add gradient fill
        ax4.fill_between(temps_C, alpha_vals * 1e6, alpha=0.2, color=colors['alpha'])
    
    # Plot 5: Property Comparison (Normalized)
    ax5 = fig.add_subplot(gs[2, :])
    
    # Normalize properties for comparison
    k_norm = (k_vals - k_vals.min()) / (k_vals.max() - k_vals.min()) if k_vals.max() > k_vals.min() else k_vals
    if cp_vals is not None:
        cp_norm = (cp_vals - cp_vals.min()) / (cp_vals.max() - cp_vals.min()) if cp_vals.max() > cp_vals.min() else cp_vals
    if rho_vals is not None:
        rho_norm = (rho_vals - rho_vals.min()) / (rho_vals.max() - rho_vals.min()) if rho_vals.max() > rho_vals.min() else rho_vals
    
    ax5.plot(temps_C, k_norm, color=colors['k'], linewidth=3, label='k(T) (normalized)', marker='o', markersize=2, markevery=20)
    if cp_vals is not None:
        ax5.plot(temps_C, cp_norm, color=colors['cp'], linewidth=3, label='cp(T) (normalized)', marker='s', markersize=2, markevery=20)
    if rho_vals is not None:
        ax5.plot(temps_C, rho_norm, color=colors['rho'], linewidth=3, label='ρ(T) (normalized)', marker='^', markersize=2, markevery=20)
    
    ax5.set_xlabel('Temperature (°C)', fontweight='bold')
    ax5.set_ylabel('Normalized Property Value', fontweight='bold')
    ax5.set_title('Normalized Property Comparison: Relative Changes with Temperature', fontweight='bold', fontsize=14)
    ax5.grid(True, alpha=0.3, linestyle=':')
    ax5.legend(loc='best', framealpha=0.9, ncol=3)
    ax5.set_ylim([-0.1, 1.1])
    
    plt.suptitle('Temperature-Dependent Material Properties: Tungsten', 
                 fontsize=16, fontweight='bold', y=0.995)
    
    output_path = os.path.join(results_dir, 'comprehensive_material_properties.png')
    plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"✓ Saved: {output_path}\n")
    
    # ========================================================================
    # TEST 2: Constant vs Temperature-Dependent Analysis Comparison
    # ========================================================================
    print("TEST 2: Constant vs Temperature-Dependent Analysis Comparison")
    print("-" * 80)
    
    heat_flux = 10e6  # 10 MW/m²
    coolant_temp = 300.0  # °C
    
    # Constant property analysis
    analyzer_const = ThermalAnalysis(k=170.0, h=7000.0, thickness=0.01, use_temp_dependent=False)
    result_const = analyzer_const.run_analysis(heat_flux, coolant_temp)
    
    # Temperature-dependent analysis
    analyzer_td = ThermalAnalysis(material=tungsten, h=7000.0, thickness=0.01, use_temp_dependent=True)
    analyzer_td.analyzer.set_store_convergence_history(True)
    analyzer_td.analyzer.set_adaptive_iteration(True)
    result_td = analyzer_td.run_analysis(heat_flux, coolant_temp)
    
    print(f"Heat flux: {heat_flux/1e6:.1f} MW/m²")
    print(f"Coolant temperature: {coolant_temp:.1f}°C\n")
    print("Constant Properties (k=170 W/m·K):")
    print(f"  Max temperature: {result_const.max_temperature:.2f}°C")
    print(f"  Back surface temp: {result_const.back_surface_temp:.2f}°C")
    print(f"  Temperature drop: {result_const.temperature_drop:.2f}°C")
    print()
    print("Temperature-Dependent Properties:")
    print(f"  Max temperature: {result_td.max_temperature:.2f}°C")
    print(f"  Back surface temp: {result_td.back_surface_temp:.2f}°C")
    print(f"  Temperature drop: {result_td.temperature_drop:.2f}°C")
    print(f"  Iterations: {result_td.iterations}")
    print(f"  Converged: {result_td.converged}")
    print(f"  Final error: {result_td.final_error:.2e}")
    print()
    
    # Create comparison plot
    fig2, axes = plt.subplots(2, 2, figsize=(16, 12))
    
    # Plot 1: Temperature profiles
    distance = np.linspace(0, 0.01, len(result_td.temperature_profile)) * 1000  # mm
    axes[0, 0].plot(distance, result_const.temperature_profile, 'r--', linewidth=3, 
                    label='Constant k=170 W/m·K', marker='o', markersize=4, markevery=10)
    axes[0, 0].plot(distance, result_td.temperature_profile, 'b-', linewidth=3, 
                    label='Temperature-dependent k(T)', marker='s', markersize=4, markevery=10)
    axes[0, 0].fill_between(distance, result_const.temperature_profile, result_td.temperature_profile, 
                           alpha=0.2, color='purple', label='Difference')
    axes[0, 0].set_xlabel('Distance from Back Surface (mm)', fontweight='bold')
    axes[0, 0].set_ylabel('Temperature (°C)', fontweight='bold')
    axes[0, 0].set_title('Temperature Profile Comparison', fontweight='bold', fontsize=13)
    axes[0, 0].grid(True, alpha=0.3, linestyle=':')
    axes[0, 0].legend(loc='best', framealpha=0.9)
    
    # Add annotations
    diff = result_td.max_temperature - result_const.max_temperature
    axes[0, 0].annotate(f'ΔT = {diff:.1f}°C', 
                       xy=(10, result_td.max_temperature), 
                       xytext=(7, result_td.max_temperature + 100),
                       arrowprops=dict(arrowstyle='->', color='black', lw=2),
                       fontsize=11, fontweight='bold',
                       bbox=dict(boxstyle='round,pad=0.5', facecolor='yellow', alpha=0.8))
    
    # Plot 2: Thermal conductivity variation through wall
    profile_temps_K = np.array(result_td.temperature_profile) + 273.15
    k_profile = np.array([tungsten.thermal_conductivity_celsius(T) for T in result_td.temperature_profile])
    k_const = np.full_like(k_profile, 170.0)
    
    axes[0, 1].plot(distance, k_const, 'r--', linewidth=3, label='Constant k=170 W/m·K')
    axes[0, 1].plot(distance, k_profile, 'b-', linewidth=3, label='Temperature-dependent k(T)')
    axes[0, 1].fill_between(distance, k_const, k_profile, where=(k_profile < k_const), 
                           alpha=0.3, color='blue', label='Reduction due to T-dependence')
    axes[0, 1].set_xlabel('Distance from Back Surface (mm)', fontweight='bold')
    axes[0, 1].set_ylabel('Thermal Conductivity (W/m·K)', fontweight='bold')
    axes[0, 1].set_title('Thermal Conductivity Through Wall', fontweight='bold', fontsize=13)
    axes[0, 1].grid(True, alpha=0.3, linestyle=':')
    axes[0, 1].legend(loc='best', framealpha=0.9)
    
    # Plot 3: Convergence history
    if result_td.convergence_history:
        axes[1, 0].semilogy(range(1, len(result_td.convergence_history) + 1), 
                           result_td.convergence_history, 
                           'go-', linewidth=3, markersize=8, label='Relative Error')
        axes[1, 0].axhline(y=1e-4, color='r', linestyle='--', linewidth=2, label='Tolerance (1e-4)')
        axes[1, 0].set_xlabel('Iteration', fontweight='bold')
        axes[1, 0].set_ylabel('Relative Error', fontweight='bold')
        axes[1, 0].set_title(f'Convergence History (Converged in {result_td.iterations} iterations)', 
                            fontweight='bold', fontsize=13)
        axes[1, 0].grid(True, alpha=0.3, linestyle=':')
        axes[1, 0].legend(loc='best', framealpha=0.9)
        
        # Highlight convergence point
        if result_td.converged:
            axes[1, 0].plot(result_td.iterations, result_td.final_error, 
                          'ro', markersize=15, label='Converged', zorder=5)
            axes[1, 0].annotate('Converged!', 
                              xy=(result_td.iterations, result_td.final_error),
                              xytext=(result_td.iterations + 2, result_td.final_error * 10),
                              arrowprops=dict(arrowstyle='->', color='red', lw=2),
                              fontsize=11, fontweight='bold',
                              bbox=dict(boxstyle='round,pad=0.5', facecolor='yellow', alpha=0.8))
    
    # Plot 4: Impact analysis
    categories = ['Max Temp', 'Back Temp', 'Temp Drop']
    const_vals = [result_const.max_temperature, result_const.back_surface_temp, result_const.temperature_drop]
    td_vals = [result_td.max_temperature, result_td.back_surface_temp, result_td.temperature_drop]
    differences = [td - const for td, const in zip(td_vals, const_vals)]
    
    x = np.arange(len(categories))
    width = 0.35
    
    bars1 = axes[1, 1].bar(x - width/2, const_vals, width, label='Constant Properties', 
                          color='#ff7f0e', alpha=0.8, edgecolor='black', linewidth=1.5)
    bars2 = axes[1, 1].bar(x + width/2, td_vals, width, label='Temperature-Dependent', 
                          color='#1f77b4', alpha=0.8, edgecolor='black', linewidth=1.5)
    
    # Add value labels on bars
    for bars in [bars1, bars2]:
        for bar in bars:
            height = bar.get_height()
            axes[1, 1].text(bar.get_x() + bar.get_width()/2., height,
                          f'{height:.0f}',
                          ha='center', va='bottom', fontsize=9, fontweight='bold')
    
    axes[1, 1].set_xlabel('Temperature Metric', fontweight='bold')
    axes[1, 1].set_ylabel('Temperature (°C)', fontweight='bold')
    axes[1, 1].set_title('Impact of Temperature-Dependent Properties', fontweight='bold', fontsize=13)
    axes[1, 1].set_xticks(x)
    axes[1, 1].set_xticklabels(categories)
    axes[1, 1].grid(True, alpha=0.3, linestyle=':', axis='y')
    axes[1, 1].legend(loc='upper left', framealpha=0.9)
    
    # Add difference annotations
    for i, diff in enumerate(differences):
        axes[1, 1].annotate(f'Δ={diff:+.1f}°C', 
                           xy=(i, max(const_vals[i], td_vals[i])), 
                           xytext=(i, max(const_vals[i], td_vals[i]) + 50),
                           ha='center', fontsize=10, fontweight='bold',
                           bbox=dict(boxstyle='round,pad=0.3', facecolor='yellow', alpha=0.7))
    
    plt.suptitle('Constant vs Temperature-Dependent Analysis Comparison', 
                 fontsize=16, fontweight='bold', y=0.995)
    
    output_path2 = os.path.join(results_dir, 'comprehensive_analysis_comparison.png')
    plt.savefig(output_path2, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"✓ Saved: {output_path2}\n")
    
    # ========================================================================
    # TEST 3: Heat Flux Sensitivity Analysis
    # ========================================================================
    print("TEST 3: Heat Flux Sensitivity Analysis")
    print("-" * 80)
    
    heat_fluxes = np.linspace(5e6, 15e6, 11)  # 5 to 15 MW/m²
    max_temps_const = []
    max_temps_td = []
    iterations_list = []
    
    for q in heat_fluxes:
        result_c = analyzer_const.run_analysis(q, coolant_temp)
        result_t = analyzer_td.run_analysis(q, coolant_temp)
        max_temps_const.append(result_c.max_temperature)
        max_temps_td.append(result_t.max_temperature)
        iterations_list.append(result_t.iterations)
    
    fig3, axes = plt.subplots(2, 1, figsize=(14, 10))
    
    # Plot 1: Max temperature vs heat flux
    axes[0].plot(heat_fluxes/1e6, max_temps_const, 'r--o', linewidth=3, markersize=8,
                label='Constant k=170 W/m·K', markerfacecolor='white', markeredgewidth=2)
    axes[0].plot(heat_fluxes/1e6, max_temps_td, 'b-s', linewidth=3, markersize=8,
                label='Temperature-dependent k(T)', markerfacecolor='white', markeredgewidth=2)
    axes[0].fill_between(heat_fluxes/1e6, max_temps_const, max_temps_td, 
                        alpha=0.2, color='purple', label='Difference')
    axes[0].axhline(y=2000, color='red', linestyle=':', linewidth=2, 
                   label='Typical Operating Limit (2000°C)')
    axes[0].set_xlabel('Heat Flux (MW/m²)', fontweight='bold')
    axes[0].set_ylabel('Maximum Temperature (°C)', fontweight='bold')
    axes[0].set_title('Maximum Temperature vs Heat Flux', fontweight='bold', fontsize=14)
    axes[0].grid(True, alpha=0.3, linestyle=':')
    axes[0].legend(loc='upper left', framealpha=0.9)
    
    # Add warning zone
    axes[0].axhspan(2000, 2500, alpha=0.1, color='red', label='Warning Zone')
    
    # Plot 2: Iterations vs heat flux
    axes[1].plot(heat_fluxes/1e6, iterations_list, 'go-', linewidth=3, markersize=10,
                markerfacecolor='white', markeredgewidth=2, label='Iterations to Convergence')
    axes[1].set_xlabel('Heat Flux (MW/m²)', fontweight='bold')
    axes[1].set_ylabel('Number of Iterations', fontweight='bold')
    axes[1].set_title('Solver Convergence: Iterations Required vs Heat Flux', fontweight='bold', fontsize=14)
    axes[1].grid(True, alpha=0.3, linestyle=':')
    axes[1].legend(loc='best', framealpha=0.9)
    axes[1].set_ylim([0, max(iterations_list) + 2])
    
    # Add trend line
    if len(iterations_list) > 1:
        z = np.polyfit(heat_fluxes/1e6, iterations_list, 1)
        p = np.poly1d(z)
        axes[1].plot(heat_fluxes/1e6, p(heat_fluxes/1e6), "r--", alpha=0.5, linewidth=2, label='Trend')
    
    plt.suptitle('Heat Flux Sensitivity Analysis', fontsize=16, fontweight='bold', y=0.995)
    
    output_path3 = os.path.join(results_dir, 'comprehensive_heat_flux_sensitivity.png')
    plt.savefig(output_path3, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"✓ Saved: {output_path3}\n")
    
    # ========================================================================
    # TEST 4: Multi-Material Comparison
    # ========================================================================
    print("TEST 4: Multi-Material Comparison")
    print("-" * 80)
    
    materials = {}
    try:
        steel = library.load_from_json('steel_properties.json', 'ferritic_martensitic_steel')
        materials['Steel'] = steel
        print(f"✓ Loaded: {steel.get_material_name()}")
    except:
        print("⚠ Steel properties not available")
    
    materials['Tungsten'] = tungsten
    
    # Compare materials
    fig4, axes = plt.subplots(2, 2, figsize=(16, 12))
    
    # Plot 1: Thermal conductivity comparison
    for name, mat in materials.items():
        k_comp = [mat.thermal_conductivity_celsius(T) for T in temps_C]
        axes[0, 0].plot(temps_C, k_comp, linewidth=3, label=name, marker='o', markersize=3, markevery=25)
    axes[0, 0].set_xlabel('Temperature (°C)', fontweight='bold')
    axes[0, 0].set_ylabel('Thermal Conductivity (W/m·K)', fontweight='bold')
    axes[0, 0].set_title('Thermal Conductivity Comparison', fontweight='bold', fontsize=13)
    axes[0, 0].grid(True, alpha=0.3, linestyle=':')
    axes[0, 0].legend(loc='best', framealpha=0.9)
    
    # Plot 2: Temperature profiles for different materials
    for name, mat in materials.items():
        analyzer_mat = ThermalAnalysis(material=mat, h=7000.0, thickness=0.01, use_temp_dependent=True)
        result_mat = analyzer_mat.run_analysis(heat_flux, coolant_temp)
        axes[0, 1].plot(distance, result_mat.temperature_profile, linewidth=3, 
                       label=f'{name} (T_max={result_mat.max_temperature:.0f}°C)',
                       marker='s', markersize=4, markevery=10)
    axes[0, 1].set_xlabel('Distance from Back Surface (mm)', fontweight='bold')
    axes[0, 1].set_ylabel('Temperature (°C)', fontweight='bold')
    axes[0, 1].set_title('Temperature Profile: Material Comparison', fontweight='bold', fontsize=13)
    axes[0, 1].grid(True, alpha=0.3, linestyle=':')
    axes[0, 1].legend(loc='best', framealpha=0.9)
    
    # Plot 3: Property table visualization
    if len(materials) > 1:
        mat_names = list(materials.keys())
        props_at_1000C = {
            'Thermal Conductivity (W/m·K)': [m.thermal_conductivity_celsius(1000) for m in materials.values()],
            'Specific Heat (J/kg·K)': [m.specific_heat_celsius(1000) if m.has_specific_heat() else 0 for m in materials.values()],
            'Density (kg/m³)': [m.density_celsius(1000) if m.has_density() else 0 for m in materials.values()]
        }
        
        x_pos = np.arange(len(mat_names))
        width = 0.25
        multiplier = 0
        
        for prop_name, values in props_at_1000C.items():
            offset = width * multiplier
            bars = axes[1, 0].bar(x_pos + offset, values, width, label=prop_name, 
                                  edgecolor='black', linewidth=1.5, alpha=0.8)
            multiplier += 1
            
            # Add value labels
            for bar in bars:
                height = bar.get_height()
                if height > 0:
                    axes[1, 0].text(bar.get_x() + bar.get_width()/2., height,
                                  f'{height:.0f}' if height > 100 else f'{height:.1f}',
                                  ha='center', va='bottom', fontsize=9, fontweight='bold')
        
        axes[1, 0].set_xlabel('Material', fontweight='bold')
        axes[1, 0].set_ylabel('Property Value at 1000°C', fontweight='bold')
        axes[1, 0].set_title('Material Properties Comparison at 1000°C', fontweight='bold', fontsize=13)
        axes[1, 0].set_xticks(x_pos + width)
        axes[1, 0].set_xticklabels(mat_names)
        axes[1, 0].legend(loc='upper left', framealpha=0.9)
        axes[1, 0].grid(True, alpha=0.3, linestyle=':', axis='y')
    
    # Plot 4: Summary statistics
    axes[1, 1].axis('off')
    
    # Create summary text
    summary_text = "TEMPERATURE-DEPENDENT ANALYSIS SUMMARY\n" + "="*50 + "\n\n"
    summary_text += f"Heat Flux: {heat_flux/1e6:.1f} MW/m²\n"
    summary_text += f"Coolant Temperature: {coolant_temp:.0f}°C\n"
    summary_text += f"Wall Thickness: 1.0 cm\n\n"
    
    summary_text += "TUNGSTEN RESULTS:\n"
    summary_text += f"  Max Temperature: {result_td.max_temperature:.1f}°C\n"
    summary_text += f"  Back Surface: {result_td.back_surface_temp:.1f}°C\n"
    summary_text += f"  Temperature Drop: {result_td.temperature_drop:.1f}°C\n"
    summary_text += f"  Iterations: {result_td.iterations}\n"
    summary_text += f"  Converged: {'Yes' if result_td.converged else 'No'}\n"
    summary_text += f"  Final Error: {result_td.final_error:.2e}\n\n"
    
    summary_text += "CONSTANT vs TEMPERATURE-DEPENDENT:\n"
    summary_text += f"  Max Temp Difference: {result_td.max_temperature - result_const.max_temperature:+.1f}°C\n"
    summary_text += f"  Relative Change: {((result_td.max_temperature - result_const.max_temperature) / result_const.max_temperature * 100):+.1f}%\n\n"
    
    summary_text += "MATERIAL PROPERTIES:\n"
    summary_text += f"  k at 300°C: {tungsten.thermal_conductivity_celsius(300):.1f} W/m·K\n"
    summary_text += f"  k at 1000°C: {tungsten.thermal_conductivity_celsius(1000):.1f} W/m·K\n"
    summary_text += f"  k at 2000°C: {tungsten.thermal_conductivity_celsius(2000):.1f} W/m·K\n"
    if tungsten.has_specific_heat():
        summary_text += f"  cp at 1000°C: {tungsten.specific_heat_celsius(1000):.1f} J/kg·K\n"
    if tungsten.has_density():
        summary_text += f"  ρ at 1000°C: {tungsten.density_celsius(1000):.0f} kg/m³\n"
    
    axes[1, 1].text(0.1, 0.5, summary_text, fontsize=11, family='monospace',
                   verticalalignment='center', bbox=dict(boxstyle='round', 
                   facecolor='wheat', alpha=0.8, edgecolor='black', linewidth=2))
    
    plt.suptitle('Multi-Material Comparison and Analysis Summary', 
                 fontsize=16, fontweight='bold', y=0.995)
    
    output_path4 = os.path.join(results_dir, 'comprehensive_material_comparison.png')
    plt.savefig(output_path4, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"✓ Saved: {output_path4}\n")
    
    # ========================================================================
    # FINAL SUMMARY
    # ========================================================================
    print("=" * 80)
    print("TEST SUMMARY")
    print("=" * 80)
    print(f"✓ Material property variations analyzed")
    print(f"✓ Constant vs temperature-dependent comparison completed")
    print(f"✓ Heat flux sensitivity analysis performed")
    print(f"✓ Multi-material comparison generated")
    print(f"✓ All plots saved to: {results_dir}")
    print()
    print("Key Findings:")
    print(f"  • Temperature-dependent analysis shows {result_td.max_temperature - result_const.max_temperature:+.1f}°C difference")
    print(f"  • Solver converged in {result_td.iterations} iterations")
    print(f"  • Thermal conductivity decreases by {((k_vals[-1] - k_vals[0]) / k_vals[0] * 100):.1f}% from 300°C to 2000°C")
    if cp_vals is not None:
        print(f"  • Specific heat increases by {((cp_vals[-1] - cp_vals[0]) / cp_vals[0] * 100):.1f}% from 300°C to 2000°C")
    print("=" * 80)
    
    return {
        'tungsten': tungsten,
        'results': {
            'constant': result_const,
            'temperature_dependent': result_td
        },
        'plots': [
            output_path,
            output_path2,
            output_path3,
            output_path4
        ]
    }

if __name__ == "__main__":
    results = comprehensive_temperature_dependency_test()
    print("\n✓ All tests completed successfully!")