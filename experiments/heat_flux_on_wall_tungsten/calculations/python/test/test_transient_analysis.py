"""
Comprehensive Test Suite for Transient Thermal Analysis (Startup/Shutdown)

This test suite demonstrates transient thermal analysis capabilities for
fusion reactor startup and shutdown scenarios with high-fidelity visualizations.

Features:
- Startup analysis with heat flux ramp-up
- Shutdown analysis with cooling
- Custom transient scenarios
- Temperature evolution heatmaps
- 3D surface plots
- Time-lapse animations
- Multi-scenario comparisons
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from thermal_analysis import ThermalAnalysis, MaterialLibrary, TransientResult
import thermal_analysis_py
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch
from matplotlib.colors import LinearSegmentedColormap
from mpl_toolkits.mplot3d import Axes3D
from matplotlib.animation import FuncAnimation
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

# Custom colormap for temperature visualization
colors_temp = ['#000080', '#0000FF', '#00FFFF', '#00FF00', '#FFFF00', '#FF8000', '#FF0000', '#800000']
n_bins = 256
temp_cmap = LinearSegmentedColormap.from_list('temperature', colors_temp, N=n_bins)

def comprehensive_transient_analysis_test():
    """
    Comprehensive test of transient thermal analysis.
    Generates multiple visually striking plots and animations.
    """
    
    print("=" * 80)
    print("COMPREHENSIVE TRANSIENT THERMAL ANALYSIS TEST")
    print("=" * 80)
    print()
    
    # Initialize
    library = MaterialLibrary()
    results_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'results')
    os.makedirs(results_dir, exist_ok=True)
    
    # Load material with extended properties (required for transient analysis)
    print("Loading material properties...")
    tungsten = library.load_from_json('tungsten_properties.json', 'tungsten')
    print(f"✓ Loaded: {tungsten.get_material_name()}")
    print(f"  Has specific heat: {tungsten.has_specific_heat()}")
    print(f"  Has density: {tungsten.has_density()}")
    if not tungsten.has_specific_heat() or not tungsten.has_density():
        print("⚠ WARNING: Material missing cp or ρ - transient analysis may use fallback values")
    print()
    
    # Create analyzer
    analyzer = ThermalAnalysis(material=tungsten, h=7000.0, thickness=0.01, use_temp_dependent=True)
    
    # ========================================================================
    # TEST 1: Startup Analysis - Heat Flux Ramp-Up
    # ========================================================================
    print("TEST 1: Startup Analysis - Heat Flux Ramp-Up")
    print("-" * 80)
    
    initial_temp = 300.0  # °C
    final_heat_flux = 10e6  # 10 MW/m²
    coolant_temp = 300.0  # °C
    startup_time = 100.0  # seconds
    
    print(f"Initial temperature: {initial_temp:.0f}°C")
    print(f"Final heat flux: {final_heat_flux/1e6:.1f} MW/m²")
    print(f"Coolant temperature: {coolant_temp:.0f}°C")
    print(f"Startup time: {startup_time:.0f} seconds")
    print("Running startup analysis...")
    
    result_startup = analyzer.run_startup(
        initial_temp=initial_temp,
        heat_flux=final_heat_flux,
        coolant_temp=coolant_temp,
        total_time=startup_time,
        dt=0.0,  # Auto-calculate
        n_spatial_points=100
    )
    
    print(f"✓ Completed: {result_startup.time_steps} time steps")
    print(f"  Final max temperature: {result_startup.max_temperature_history[-1]:.1f}°C")
    print(f"  Final back surface temp: {result_startup.back_surface_temp_history[-1]:.1f}°C")
    print()
    
    # Create comprehensive startup visualization
    fig1 = plt.figure(figsize=(18, 12))
    gs = fig1.add_gridspec(3, 3, hspace=0.35, wspace=0.3)
    
    # Plot 1: Temperature evolution over time (key locations)
    ax1 = fig1.add_subplot(gs[0, 0])
    ax1.plot(result_startup.time_points, result_startup.max_temperature_history, 
             'r-', linewidth=3, label='Plasma-facing surface', marker='o', markersize=4, markevery=10)
    ax1.plot(result_startup.time_points, result_startup.back_surface_temp_history, 
             'b-', linewidth=3, label='Coolant interface', marker='s', markersize=4, markevery=10)
    ax1.axhline(y=2000, color='orange', linestyle='--', linewidth=2, label='Operating limit (2000°C)')
    ax1.fill_between(result_startup.time_points, 2000, 2500, alpha=0.1, color='red', label='Warning zone')
    ax1.set_xlabel('Time (s)', fontweight='bold')
    ax1.set_ylabel('Temperature (°C)', fontweight='bold')
    ax1.set_title('Temperature Evolution: Startup', fontweight='bold', fontsize=13)
    ax1.grid(True, alpha=0.3, linestyle=':')
    ax1.legend(loc='best', framealpha=0.9)
    
    # Plot 2: Temperature profile evolution (heatmap)
    ax2 = fig1.add_subplot(gs[0, 1:])
    distance = np.linspace(0, 10, len(result_startup.temperature_history[0]))  # mm
    time_array = result_startup.time_points
    
    # Create 2D array for heatmap
    temp_2d = np.array([profile for profile in result_startup.temperature_history])
    
    im = ax2.contourf(time_array, distance, temp_2d.T, levels=50, cmap=temp_cmap, extend='both')
    ax2.contour(time_array, distance, temp_2d.T, levels=20, colors='black', alpha=0.2, linewidths=0.5)
    cbar = plt.colorbar(im, ax=ax2)
    cbar.set_label('Temperature (°C)', fontweight='bold', rotation=270, labelpad=20)
    ax2.set_xlabel('Time (s)', fontweight='bold')
    ax2.set_ylabel('Distance from Back Surface (mm)', fontweight='bold')
    ax2.set_title('Temperature Profile Evolution: Startup Heatmap', fontweight='bold', fontsize=13)
    
    # Add annotations
    ax2.annotate('Plasma\nSurface', xy=(startup_time*0.9, 10), 
                xytext=(startup_time*0.7, 8),
                arrowprops=dict(arrowstyle='->', color='white', lw=2),
                fontsize=10, fontweight='bold', color='white',
                bbox=dict(boxstyle='round,pad=0.5', facecolor='black', alpha=0.7))
    ax2.annotate('Coolant\nInterface', xy=(startup_time*0.9, 0), 
                xytext=(startup_time*0.7, 2),
                arrowprops=dict(arrowstyle='->', color='white', lw=2),
                fontsize=10, fontweight='bold', color='white',
                bbox=dict(boxstyle='round,pad=0.5', facecolor='black', alpha=0.7))
    
    # Plot 3: Temperature profiles at selected times
    ax3 = fig1.add_subplot(gs[1, :])
    selected_times = [0, startup_time*0.25, startup_time*0.5, startup_time*0.75, startup_time]
    colors_time = ['#0000FF', '#00FFFF', '#00FF00', '#FFFF00', '#FF0000']
    
    for i, t in enumerate(selected_times):
        idx = np.argmin(np.abs(result_startup.time_points - t))
        profile = result_startup.temperature_history[idx]
        ax3.plot(distance, profile, linewidth=3, 
                label=f't = {result_startup.time_points[idx]:.1f} s',
                color=colors_time[i], marker='o', markersize=3, markevery=10)
    
    ax3.set_xlabel('Distance from Back Surface (mm)', fontweight='bold')
    ax3.set_ylabel('Temperature (°C)', fontweight='bold')
    ax3.set_title('Temperature Profiles at Selected Times: Startup', fontweight='bold', fontsize=13)
    ax3.grid(True, alpha=0.3, linestyle=':')
    ax3.legend(loc='best', framealpha=0.9, ncol=3)
    
    # Plot 4: Temperature gradient evolution
    ax4 = fig1.add_subplot(gs[2, 0])
    temp_gradients = []
    for profile in result_startup.temperature_history:
        grad = np.gradient(profile, distance)
        temp_gradients.append(np.max(np.abs(grad)))
    
    ax4.plot(result_startup.time_points, temp_gradients, 'g-', linewidth=3, marker='o', markersize=4, markevery=10)
    ax4.set_xlabel('Time (s)', fontweight='bold')
    ax4.set_ylabel('Max Temperature Gradient (°C/mm)', fontweight='bold')
    ax4.set_title('Temperature Gradient Evolution', fontweight='bold', fontsize=13)
    ax4.grid(True, alpha=0.3, linestyle=':')
    
    # Plot 5: Heat flux profile (ramp-up)
    ax5 = fig1.add_subplot(gs[2, 1])
    # Calculate heat flux at each time (ramp over first 10% of time)
    ramp_time = startup_time * 0.1
    heat_flux_profile = []
    for t in result_startup.time_points:
        if t < ramp_time:
            q = final_heat_flux * (t / ramp_time)
        else:
            q = final_heat_flux
        heat_flux_profile.append(q / 1e6)  # Convert to MW/m²
    
    ax5.plot(result_startup.time_points, heat_flux_profile, 'r-', linewidth=3, marker='s', markersize=4, markevery=10)
    ax5.fill_between(result_startup.time_points, heat_flux_profile, alpha=0.3, color='red')
    ax5.set_xlabel('Time (s)', fontweight='bold')
    ax5.set_ylabel('Heat Flux (MW/m²)', fontweight='bold')
    ax5.set_title('Heat Flux Profile: Startup Ramp', fontweight='bold', fontsize=13)
    ax5.grid(True, alpha=0.3, linestyle=':')
    
    # Plot 6: Summary statistics
    ax6 = fig1.add_subplot(gs[2, 2])
    ax6.axis('off')
    
    summary_text = "STARTUP ANALYSIS SUMMARY\n" + "="*40 + "\n\n"
    summary_text += f"Initial Temp: {initial_temp:.0f}°C\n"
    summary_text += f"Final Max Temp: {result_startup.max_temperature_history[-1]:.1f}°C\n"
    summary_text += f"Final Back Temp: {result_startup.back_surface_temp_history[-1]:.1f}°C\n"
    summary_text += f"Temperature Rise: {result_startup.max_temperature_history[-1] - initial_temp:.1f}°C\n\n"
    summary_text += f"Time Steps: {result_startup.time_steps}\n"
    summary_text += f"Time Points Saved: {len(result_startup.time_points)}\n"
    summary_text += f"Final Time: {result_startup.final_time:.2f} s\n\n"
    summary_text += f"Heat Flux: {final_heat_flux/1e6:.1f} MW/m²\n"
    summary_text += f"Coolant Temp: {coolant_temp:.0f}°C\n"
    
    ax6.text(0.1, 0.5, summary_text, fontsize=10, family='monospace',
            verticalalignment='center', bbox=dict(boxstyle='round', 
            facecolor='lightblue', alpha=0.8, edgecolor='black', linewidth=2))
    
    plt.suptitle('Reactor Startup Analysis: Transient Thermal Response', 
                 fontsize=16, fontweight='bold', y=0.995)
    
    output_path1 = os.path.join(results_dir, 'transient_startup_analysis.png')
    plt.savefig(output_path1, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"✓ Saved: {output_path1}\n")
    
    # ========================================================================
    # TEST 2: Shutdown Analysis - Cooling Down
    # ========================================================================
    print("TEST 2: Shutdown Analysis - Cooling Down")
    print("-" * 80)
    
    # Start from steady-state temperature
    steady_state_result = analyzer.run_analysis(final_heat_flux, coolant_temp)
    shutdown_initial_temp = steady_state_result.max_temperature
    shutdown_time = 200.0  # seconds
    
    print(f"Initial temperature: {shutdown_initial_temp:.1f}°C (steady-state)")
    print(f"Coolant temperature: {coolant_temp:.0f}°C")
    print(f"Shutdown time: {shutdown_time:.0f} seconds")
    print("Running shutdown analysis...")
    
    result_shutdown = analyzer.run_shutdown(
        initial_temp=shutdown_initial_temp,
        coolant_temp=coolant_temp,
        total_time=shutdown_time,
        dt=0.0,
        n_spatial_points=100
    )
    
    print(f"✓ Completed: {result_shutdown.time_steps} time steps")
    print(f"  Final max temperature: {result_shutdown.max_temperature_history[-1]:.1f}°C")
    print(f"  Temperature drop: {shutdown_initial_temp - result_shutdown.max_temperature_history[-1]:.1f}°C")
    print()
    
    # Create shutdown visualization
    fig2 = plt.figure(figsize=(18, 12))
    gs2 = fig2.add_gridspec(3, 3, hspace=0.35, wspace=0.3)
    
    # Similar plots for shutdown
    ax1 = fig2.add_subplot(gs2[0, 0])
    ax1.plot(result_shutdown.time_points, result_shutdown.max_temperature_history, 
             'r-', linewidth=3, label='Plasma-facing surface', marker='o', markersize=4, markevery=10)
    ax1.plot(result_shutdown.time_points, result_shutdown.back_surface_temp_history, 
             'b-', linewidth=3, label='Coolant interface', marker='s', markersize=4, markevery=10)
    ax1.axhline(y=coolant_temp, color='green', linestyle='--', linewidth=2, label=f'Coolant temp ({coolant_temp:.0f}°C)')
    ax1.set_xlabel('Time (s)', fontweight='bold')
    ax1.set_ylabel('Temperature (°C)', fontweight='bold')
    ax1.set_title('Temperature Evolution: Shutdown', fontweight='bold', fontsize=13)
    ax1.grid(True, alpha=0.3, linestyle=':')
    ax1.legend(loc='best', framealpha=0.9)
    ax1.invert_yaxis()  # Show cooling trend
    
    # Heatmap
    ax2 = fig2.add_subplot(gs2[0, 1:])
    temp_2d_shutdown = np.array([profile for profile in result_shutdown.temperature_history])
    time_array_shutdown = result_shutdown.time_points
    
    im = ax2.contourf(time_array_shutdown, distance, temp_2d_shutdown.T, levels=50, cmap=temp_cmap, extend='both')
    ax2.contour(time_array_shutdown, distance, temp_2d_shutdown.T, levels=20, colors='black', alpha=0.2, linewidths=0.5)
    cbar = plt.colorbar(im, ax=ax2)
    cbar.set_label('Temperature (°C)', fontweight='bold', rotation=270, labelpad=20)
    ax2.set_xlabel('Time (s)', fontweight='bold')
    ax2.set_ylabel('Distance from Back Surface (mm)', fontweight='bold')
    ax2.set_title('Temperature Profile Evolution: Shutdown Heatmap', fontweight='bold', fontsize=13)
    
    # Temperature profiles at selected times
    ax3 = fig2.add_subplot(gs2[1, :])
    selected_times_shutdown = [0, shutdown_time*0.25, shutdown_time*0.5, shutdown_time*0.75, shutdown_time]
    
    for i, t in enumerate(selected_times_shutdown):
        idx = np.argmin(np.abs(result_shutdown.time_points - t))
        profile = result_shutdown.temperature_history[idx]
        ax3.plot(distance, profile, linewidth=3, 
                label=f't = {result_shutdown.time_points[idx]:.1f} s',
                color=colors_time[i], marker='o', markersize=3, markevery=10)
    
    ax3.set_xlabel('Distance from Back Surface (mm)', fontweight='bold')
    ax3.set_ylabel('Temperature (°C)', fontweight='bold')
    ax3.set_title('Temperature Profiles at Selected Times: Shutdown', fontweight='bold', fontsize=13)
    ax3.grid(True, alpha=0.3, linestyle=':')
    ax3.legend(loc='best', framealpha=0.9, ncol=3)
    
    # Cooling rate
    ax4 = fig2.add_subplot(gs2[2, 0])
    cooling_rates = []
    for i in range(1, len(result_shutdown.max_temperature_history)):
        dt = result_shutdown.time_points[i] - result_shutdown.time_points[i-1]
        dT = result_shutdown.max_temperature_history[i] - result_shutdown.max_temperature_history[i-1]
        cooling_rates.append(-dT / dt)  # Negative because cooling
    
    ax4.plot(result_shutdown.time_points[1:], cooling_rates, 'b-', linewidth=3, marker='o', markersize=4, markevery=10)
    ax4.set_xlabel('Time (s)', fontweight='bold')
    ax4.set_ylabel('Cooling Rate (°C/s)', fontweight='bold')
    ax4.set_title('Cooling Rate Evolution', fontweight='bold', fontsize=13)
    ax4.grid(True, alpha=0.3, linestyle=':')
    
    # Temperature vs time (log scale for exponential decay)
    ax5 = fig2.add_subplot(gs2[2, 1])
    temp_excess = result_shutdown.max_temperature_history - coolant_temp
    ax5.semilogy(result_shutdown.time_points, temp_excess, 'r-', linewidth=3, marker='s', markersize=4, markevery=10)
    ax5.set_xlabel('Time (s)', fontweight='bold')
    ax5.set_ylabel('Temperature Excess (log scale, °C)', fontweight='bold')
    ax5.set_title('Exponential Cooling Decay', fontweight='bold', fontsize=13)
    ax5.grid(True, alpha=0.3, linestyle=':')
    
    # Summary
    ax6 = fig2.add_subplot(gs2[2, 2])
    ax6.axis('off')
    
    summary_text = "SHUTDOWN ANALYSIS SUMMARY\n" + "="*40 + "\n\n"
    summary_text += f"Initial Temp: {shutdown_initial_temp:.1f}°C\n"
    summary_text += f"Final Max Temp: {result_shutdown.max_temperature_history[-1]:.1f}°C\n"
    summary_text += f"Temperature Drop: {shutdown_initial_temp - result_shutdown.max_temperature_history[-1]:.1f}°C\n"
    summary_text += f"Cooling Time: {shutdown_time:.0f} s\n\n"
    summary_text += f"Time Steps: {result_shutdown.time_steps}\n"
    summary_text += f"Final Time: {result_shutdown.final_time:.2f} s\n\n"
    summary_text += f"Max Cooling Rate: {max(cooling_rates):.2f}°C/s\n"
    summary_text += f"Avg Cooling Rate: {np.mean(cooling_rates):.2f}°C/s\n"
    
    ax6.text(0.1, 0.5, summary_text, fontsize=10, family='monospace',
            verticalalignment='center', bbox=dict(boxstyle='round', 
            facecolor='lightcoral', alpha=0.8, edgecolor='black', linewidth=2))
    
    plt.suptitle('Reactor Shutdown Analysis: Transient Thermal Response', 
                 fontsize=16, fontweight='bold', y=0.995)
    
    output_path2 = os.path.join(results_dir, 'transient_shutdown_analysis.png')
    plt.savefig(output_path2, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"✓ Saved: {output_path2}\n")
    
    # ========================================================================
    # TEST 3: Complete Cycle (Startup + Operation + Shutdown)
    # ========================================================================
    print("TEST 3: Complete Cycle Analysis")
    print("-" * 80)
    
    # Define cycle phases
    startup_duration = 50.0  # seconds
    operation_duration = 100.0  # seconds
    shutdown_duration = 150.0  # seconds
    total_cycle_time = startup_duration + operation_duration + shutdown_duration
    
    def heat_flux_cycle(t):
        """Heat flux profile for complete cycle"""
        if t < startup_duration:
            # Ramp up
            return final_heat_flux * (t / startup_duration)
        elif t < startup_duration + operation_duration:
            # Steady operation
            return final_heat_flux
        else:
            # Ramp down
            ramp_down_time = t - (startup_duration + operation_duration)
            ramp_down_duration = shutdown_duration
            if ramp_down_time < ramp_down_duration:
                return final_heat_flux * (1.0 - ramp_down_time / ramp_down_duration)
            else:
                return 0.0
    
    def coolant_temp_cycle(t):
        """Coolant temperature profile (may warm up slightly during operation)"""
        return coolant_temp + 20.0 * (1.0 - np.exp(-t / 30.0))
    
    print(f"Cycle phases:")
    print(f"  Startup: 0-{startup_duration:.0f} s")
    print(f"  Operation: {startup_duration:.0f}-{startup_duration + operation_duration:.0f} s")
    print(f"  Shutdown: {startup_duration + operation_duration:.0f}-{total_cycle_time:.0f} s")
    print("Running complete cycle analysis...")
    
    result_cycle = analyzer.run_transient_analysis(
        initial_temp=initial_temp,
        heat_flux_func=heat_flux_cycle,
        coolant_temp_func=coolant_temp_cycle,
        total_time=total_cycle_time,
        dt=0.0,
        n_spatial_points=100
    )
    
    print(f"✓ Completed: {result_cycle.time_steps} time steps")
    print()
    
    # Create cycle visualization
    fig3 = plt.figure(figsize=(20, 14))
    gs3 = fig3.add_gridspec(4, 3, hspace=0.4, wspace=0.3)
    
    # Plot 1: Temperature evolution (complete cycle)
    ax1 = fig3.add_subplot(gs3[0, :])
    ax1.plot(result_cycle.time_points, result_cycle.max_temperature_history, 
             'r-', linewidth=3, label='Plasma-facing surface', marker='o', markersize=3, markevery=20)
    ax1.plot(result_cycle.time_points, result_cycle.back_surface_temp_history, 
             'b-', linewidth=3, label='Coolant interface', marker='s', markersize=3, markevery=20)
    ax1.axvline(x=startup_duration, color='green', linestyle='--', linewidth=2, alpha=0.7, label='Startup complete')
    ax1.axvline(x=startup_duration + operation_duration, color='orange', linestyle='--', linewidth=2, alpha=0.7, label='Shutdown begins')
    ax1.axhline(y=2000, color='red', linestyle=':', linewidth=2, alpha=0.7, label='Operating limit')
    ax1.fill_between([startup_duration, startup_duration + operation_duration], 
                     2000, 2500, alpha=0.1, color='red', label='Operation zone')
    ax1.set_xlabel('Time (s)', fontweight='bold')
    ax1.set_ylabel('Temperature (°C)', fontweight='bold')
    ax1.set_title('Complete Cycle: Temperature Evolution', fontweight='bold', fontsize=14)
    ax1.grid(True, alpha=0.3, linestyle=':')
    ax1.legend(loc='best', framealpha=0.9, ncol=3)
    
    # Plot 2: Heat flux profile
    ax2 = fig3.add_subplot(gs3[1, 0])
    heat_flux_cycle_array = [heat_flux_cycle(t) / 1e6 for t in result_cycle.time_points]
    ax2.plot(result_cycle.time_points, heat_flux_cycle_array, 'r-', linewidth=3, marker='s', markersize=3, markevery=20)
    ax2.fill_between(result_cycle.time_points, heat_flux_cycle_array, alpha=0.3, color='red')
    ax2.axvline(x=startup_duration, color='green', linestyle='--', linewidth=2, alpha=0.7)
    ax2.axvline(x=startup_duration + operation_duration, color='orange', linestyle='--', linewidth=2, alpha=0.7)
    ax2.set_xlabel('Time (s)', fontweight='bold')
    ax2.set_ylabel('Heat Flux (MW/m²)', fontweight='bold')
    ax2.set_title('Heat Flux Profile: Complete Cycle', fontweight='bold', fontsize=13)
    ax2.grid(True, alpha=0.3, linestyle=':')
    
    # Plot 3: 3D surface plot
    ax3 = fig3.add_subplot(gs3[1, 1:], projection='3d')
    temp_2d_cycle = np.array([profile for profile in result_cycle.temperature_history])
    T_mesh, X_mesh = np.meshgrid(result_cycle.time_points, distance)
    
    surf = ax3.plot_surface(T_mesh, X_mesh, temp_2d_cycle.T, 
                            cmap=temp_cmap, alpha=0.9, linewidth=0, antialiased=True)
    ax3.set_xlabel('Time (s)', fontweight='bold')
    ax3.set_ylabel('Distance (mm)', fontweight='bold')
    ax3.set_zlabel('Temperature (°C)', fontweight='bold')
    ax3.set_title('3D Temperature Evolution', fontweight='bold', fontsize=13)
    fig3.colorbar(surf, ax=ax3, shrink=0.5, aspect=20, label='Temperature (°C)')
    
    # Plot 4: Heatmap
    ax4 = fig3.add_subplot(gs3[2, :])
    im = ax4.contourf(result_cycle.time_points, distance, temp_2d_cycle.T, levels=50, cmap=temp_cmap, extend='both')
    ax4.contour(result_cycle.time_points, distance, temp_2d_cycle.T, levels=20, colors='black', alpha=0.2, linewidths=0.5)
    ax4.axvline(x=startup_duration, color='green', linestyle='--', linewidth=2, alpha=0.7)
    ax4.axvline(x=startup_duration + operation_duration, color='orange', linestyle='--', linewidth=2, alpha=0.7)
    cbar = plt.colorbar(im, ax=ax4)
    cbar.set_label('Temperature (°C)', fontweight='bold', rotation=270, labelpad=20)
    ax4.set_xlabel('Time (s)', fontweight='bold')
    ax4.set_ylabel('Distance from Back Surface (mm)', fontweight='bold')
    ax4.set_title('Temperature Profile Evolution: Complete Cycle Heatmap', fontweight='bold', fontsize=13)
    
    # Add phase labels
    ax4.text(startup_duration/2, 8, 'STARTUP', ha='center', fontsize=12, fontweight='bold',
            bbox=dict(boxstyle='round', facecolor='lightgreen', alpha=0.7))
    ax4.text(startup_duration + operation_duration/2, 8, 'OPERATION', ha='center', fontsize=12, fontweight='bold',
            bbox=dict(boxstyle='round', facecolor='lightyellow', alpha=0.7))
    ax4.text(startup_duration + operation_duration + shutdown_duration/2, 8, 'SHUTDOWN', ha='center', fontsize=12, fontweight='bold',
            bbox=dict(boxstyle='round', facecolor='lightcoral', alpha=0.7))
    
    # Plot 5: Key metrics comparison
    ax5 = fig3.add_subplot(gs3[3, 0])
    metrics = ['Startup\nMax Temp', 'Operation\nMax Temp', 'Shutdown\nFinal Temp']
    startup_idx = np.argmin(np.abs(result_cycle.time_points - startup_duration))
    operation_idx = np.argmin(np.abs(result_cycle.time_points - (startup_duration + operation_duration/2)))
    shutdown_idx = -1
    
    metric_values = [
        result_cycle.max_temperature_history[startup_idx],
        result_cycle.max_temperature_history[operation_idx],
        result_cycle.max_temperature_history[shutdown_idx]
    ]
    
    bars = ax5.bar(metrics, metric_values, color=['lightgreen', 'lightyellow', 'lightcoral'], 
                   edgecolor='black', linewidth=2, alpha=0.8)
    ax5.axhline(y=2000, color='red', linestyle='--', linewidth=2, label='Operating limit')
    ax5.set_ylabel('Temperature (°C)', fontweight='bold')
    ax5.set_title('Key Temperature Metrics', fontweight='bold', fontsize=13)
    ax5.grid(True, alpha=0.3, linestyle=':', axis='y')
    ax5.legend(loc='best', framealpha=0.9)
    
    # Add value labels
    for bar, val in zip(bars, metric_values):
        height = bar.get_height()
        ax5.text(bar.get_x() + bar.get_width()/2., height,
                f'{val:.0f}°C', ha='center', va='bottom', fontsize=10, fontweight='bold')
    
    # Plot 6: Temperature gradient evolution
    ax6 = fig3.add_subplot(gs3[3, 1])
    temp_gradients_cycle = []
    for profile in result_cycle.temperature_history:
        grad = np.gradient(profile, distance)
        temp_gradients_cycle.append(np.max(np.abs(grad)))
    
    ax6.plot(result_cycle.time_points, temp_gradients_cycle, 'g-', linewidth=3, marker='o', markersize=3, markevery=20)
    ax6.axvline(x=startup_duration, color='green', linestyle='--', linewidth=2, alpha=0.7)
    ax6.axvline(x=startup_duration + operation_duration, color='orange', linestyle='--', linewidth=2, alpha=0.7)
    ax6.set_xlabel('Time (s)', fontweight='bold')
    ax6.set_ylabel('Max Temperature Gradient (°C/mm)', fontweight='bold')
    ax6.set_title('Temperature Gradient Evolution', fontweight='bold', fontsize=13)
    ax6.grid(True, alpha=0.3, linestyle=':')
    
    # Plot 7: Summary
    ax7 = fig3.add_subplot(gs3[3, 2])
    ax7.axis('off')
    
    summary_text = "COMPLETE CYCLE SUMMARY\n" + "="*40 + "\n\n"
    summary_text += f"Startup Duration: {startup_duration:.0f} s\n"
    summary_text += f"Operation Duration: {operation_duration:.0f} s\n"
    summary_text += f"Shutdown Duration: {shutdown_duration:.0f} s\n"
    summary_text += f"Total Cycle Time: {total_cycle_time:.0f} s\n\n"
    summary_text += f"Peak Temperature: {max(result_cycle.max_temperature_history):.1f}°C\n"
    summary_text += f"Operation Temp: {result_cycle.max_temperature_history[operation_idx]:.1f}°C\n"
    summary_text += f"Final Temp: {result_cycle.max_temperature_history[-1]:.1f}°C\n\n"
    summary_text += f"Time Steps: {result_cycle.time_steps}\n"
    summary_text += f"Converged: {'Yes' if result_cycle.converged else 'No'}\n"
    
    ax7.text(0.1, 0.5, summary_text, fontsize=10, family='monospace',
            verticalalignment='center', bbox=dict(boxstyle='round', 
            facecolor='lightblue', alpha=0.8, edgecolor='black', linewidth=2))
    
    plt.suptitle('Complete Reactor Cycle: Startup → Operation → Shutdown', 
                 fontsize=16, fontweight='bold', y=0.995)
    
    output_path3 = os.path.join(results_dir, 'transient_complete_cycle.png')
    plt.savefig(output_path3, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"✓ Saved: {output_path3}\n")
    
    # ========================================================================
    # TEST 4: Comparison Plot (Startup vs Shutdown)
    # ========================================================================
    print("TEST 4: Startup vs Shutdown Comparison")
    print("-" * 80)
    
    fig4, axes = plt.subplots(2, 2, figsize=(16, 12))
    
    # Plot 1: Temperature evolution comparison
    axes[0, 0].plot(result_startup.time_points, result_startup.max_temperature_history, 
                    'r-', linewidth=3, label='Startup: Plasma surface', marker='o', markersize=4, markevery=10)
    axes[0, 0].plot(result_shutdown.time_points, result_shutdown.max_temperature_history, 
                    'b-', linewidth=3, label='Shutdown: Plasma surface', marker='s', markersize=4, markevery=10)
    axes[0, 0].set_xlabel('Time (s)', fontweight='bold')
    axes[0, 0].set_ylabel('Temperature (°C)', fontweight='bold')
    axes[0, 0].set_title('Temperature Evolution: Startup vs Shutdown', fontweight='bold', fontsize=13)
    axes[0, 0].grid(True, alpha=0.3, linestyle=':')
    axes[0, 0].legend(loc='best', framealpha=0.9)
    
    # Plot 2: Rate of change comparison
    startup_rates = []
    for i in range(1, len(result_startup.max_temperature_history)):
        dt = result_startup.time_points[i] - result_startup.time_points[i-1]
        dT = result_startup.max_temperature_history[i] - result_startup.max_temperature_history[i-1]
        startup_rates.append(dT / dt)
    
    shutdown_rates = []
    for i in range(1, len(result_shutdown.max_temperature_history)):
        dt = result_shutdown.time_points[i] - result_shutdown.time_points[i-1]
        dT = result_shutdown.max_temperature_history[i] - result_shutdown.max_temperature_history[i-1]
        shutdown_rates.append(-dT / dt)  # Positive for comparison
    
    axes[0, 1].plot(result_startup.time_points[1:], startup_rates, 
                    'r-', linewidth=3, label='Heating rate (startup)', marker='o', markersize=4, markevery=10)
    axes[0, 1].plot(result_shutdown.time_points[1:], shutdown_rates, 
                    'b-', linewidth=3, label='Cooling rate (shutdown)', marker='s', markersize=4, markevery=10)
    axes[0, 1].set_xlabel('Time (s)', fontweight='bold')
    axes[0, 1].set_ylabel('Temperature Change Rate (°C/s)', fontweight='bold')
    axes[0, 1].set_title('Temperature Change Rates: Comparison', fontweight='bold', fontsize=13)
    axes[0, 1].grid(True, alpha=0.3, linestyle=':')
    axes[0, 1].legend(loc='best', framealpha=0.9)
    
    # Plot 3: Temperature profiles at mid-point
    mid_startup = len(result_startup.temperature_history) // 2
    mid_shutdown = len(result_shutdown.temperature_history) // 2
    
    axes[1, 0].plot(distance, result_startup.temperature_history[mid_startup], 
                    'r-', linewidth=3, label=f'Startup (t={result_startup.time_points[mid_startup]:.1f}s)', 
                    marker='o', markersize=4, markevery=10)
    axes[1, 0].plot(distance, result_shutdown.temperature_history[mid_shutdown], 
                    'b-', linewidth=3, label=f'Shutdown (t={result_shutdown.time_points[mid_shutdown]:.1f}s)', 
                    marker='s', markersize=4, markevery=10)
    axes[1, 0].set_xlabel('Distance from Back Surface (mm)', fontweight='bold')
    axes[1, 0].set_ylabel('Temperature (°C)', fontweight='bold')
    axes[1, 0].set_title('Temperature Profiles: Mid-Point Comparison', fontweight='bold', fontsize=13)
    axes[1, 0].grid(True, alpha=0.3, linestyle=':')
    axes[1, 0].legend(loc='best', framealpha=0.9)
    
    # Plot 4: Summary statistics
    axes[1, 1].axis('off')
    
    comparison_text = "STARTUP vs SHUTDOWN COMPARISON\n" + "="*50 + "\n\n"
    comparison_text += "STARTUP:\n"
    comparison_text += f"  Initial Temp: {initial_temp:.0f}°C\n"
    comparison_text += f"  Final Temp: {result_startup.max_temperature_history[-1]:.1f}°C\n"
    comparison_text += f"  Temperature Rise: {result_startup.max_temperature_history[-1] - initial_temp:.1f}°C\n"
    comparison_text += f"  Duration: {startup_time:.0f} s\n"
    comparison_text += f"  Avg Heating Rate: {np.mean(startup_rates):.2f}°C/s\n\n"
    comparison_text += "SHUTDOWN:\n"
    comparison_text += f"  Initial Temp: {shutdown_initial_temp:.1f}°C\n"
    comparison_text += f"  Final Temp: {result_shutdown.max_temperature_history[-1]:.1f}°C\n"
    comparison_text += f"  Temperature Drop: {shutdown_initial_temp - result_shutdown.max_temperature_history[-1]:.1f}°C\n"
    comparison_text += f"  Duration: {shutdown_time:.0f} s\n"
    comparison_text += f"  Avg Cooling Rate: {np.mean(shutdown_rates):.2f}°C/s\n\n"
    comparison_text += "OBSERVATIONS:\n"
    comparison_text += f"  Heating faster than cooling: {np.mean(startup_rates) > np.mean(shutdown_rates)}\n"
    comparison_text += f"  Ratio (heat/cool): {np.mean(startup_rates) / np.mean(shutdown_rates):.2f}\n"
    
    axes[1, 1].text(0.1, 0.5, comparison_text, fontsize=10, family='monospace',
                   verticalalignment='center', bbox=dict(boxstyle='round', 
                   facecolor='wheat', alpha=0.8, edgecolor='black', linewidth=2))
    
    plt.suptitle('Startup vs Shutdown: Comparative Analysis', 
                 fontsize=16, fontweight='bold', y=0.995)
    
    output_path4 = os.path.join(results_dir, 'transient_startup_shutdown_comparison.png')
    plt.savefig(output_path4, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"✓ Saved: {output_path4}\n")
    
    # ========================================================================
    # FINAL SUMMARY
    # ========================================================================
    print("=" * 80)
    print("TEST SUMMARY")
    print("=" * 80)
    print(f"✓ Startup analysis completed")
    print(f"✓ Shutdown analysis completed")
    print(f"✓ Complete cycle analysis completed")
    print(f"✓ Comparison analysis generated")
    print(f"✓ All plots saved to: {results_dir}")
    print()
    print("Key Findings:")
    print(f"  • Startup: Temperature rises from {initial_temp:.0f}°C to {result_startup.max_temperature_history[-1]:.1f}°C")
    print(f"  • Shutdown: Temperature drops from {shutdown_initial_temp:.1f}°C to {result_shutdown.max_temperature_history[-1]:.1f}°C")
    print(f"  • Peak cycle temperature: {max(result_cycle.max_temperature_history):.1f}°C")
    print(f"  • Heating rate: {np.mean(startup_rates):.2f}°C/s (avg)")
    print(f"  • Cooling rate: {np.mean(shutdown_rates):.2f}°C/s (avg)")
    print("=" * 80)
    
    return {
        'startup': result_startup,
        'shutdown': result_shutdown,
        'cycle': result_cycle,
        'plots': [
            output_path1,
            output_path2,
            output_path3,
            output_path4
        ]
    }

if __name__ == "__main__":
    results = comprehensive_transient_analysis_test()
    print("\n✓ All transient analysis tests completed successfully!")
    print(f"\nGenerated {len(results['plots'])} high-fidelity visualization plots.")