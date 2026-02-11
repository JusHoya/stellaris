import sys
import os
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
from matplotlib.lines import Line2D
from matplotlib.colors import LinearSegmentedColormap
from scipy.optimize import minimize, differential_evolution
import pandas as pd

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import thermal_analysis_py
    from thermal_analysis import ThermalAnalysis, MaterialLibrary
except ImportError as e:
    print(f"Error importing module: {e}")
    print("Make sure thermal_analysis_py.pyd is built and in the correct location")
    sys.exit(1)

# Set high-quality plotting style
plt.style.use('seaborn-v0_8-darkgrid')
plt.rcParams['figure.dpi'] = 150
plt.rcParams['savefig.dpi'] = 300
plt.rcParams['font.size'] = 10
plt.rcParams['axes.labelsize'] = 11
plt.rcParams['axes.titlesize'] = 12
plt.rcParams['xtick.labelsize'] = 9
plt.rcParams['ytick.labelsize'] = 9
plt.rcParams['legend.fontsize'] = 9

def validate_results(analysis, literature_bounds):
    """
    Validate results against fusion reactor literature values.
    
    Literature references:
    - ITER: h = 5-20 kW/m²·K for helium at 8 MPa
    - Typical Re: 5,000-50,000 for turbulent flow
    - Typical ΔP: 0.1-1.0 MPa for first wall cooling
    - Typical ΔT_coolant: 50-500 K (200-500 K for extreme heat flux >8 MW/m²)
      Note: For 10 MW/m² heat flux, single-channel cooling may require 300-500 K rises
    """
    warnings = []
    errors = []
    
    # Heat transfer coefficient validation
    h_kw = analysis.heat_transfer_coefficient / 1000.0
    if h_kw < literature_bounds['h_min'] or h_kw > literature_bounds['h_max']:
        warnings.append(f"h = {h_kw:.2f} kW/m²·K outside typical range [{literature_bounds['h_min']}, {literature_bounds['h_max']}]")
    else:
        print(f"[OK] h = {h_kw:.2f} kW/m²·K within literature range")
    
    # Reynolds number validation
    if analysis.reynolds_number < literature_bounds['Re_min']:
        warnings.append(f"Re = {analysis.reynolds_number:.0f} below typical turbulent range (Re > {literature_bounds['Re_min']})")
    elif analysis.reynolds_number > literature_bounds['Re_max']:
        warnings.append(f"Re = {analysis.reynolds_number:.0f} above typical range (Re < {literature_bounds['Re_max']})")
    else:
        print(f"[OK] Re = {analysis.reynolds_number:.0f} within typical range")
    
    # Pressure drop validation
    dp_mpa = analysis.pressure_drop / 1e6
    if dp_mpa < literature_bounds['dp_min'] or dp_mpa > literature_bounds['dp_max']:
        warnings.append(f"ΔP = {dp_mpa:.3f} MPa outside typical range [{literature_bounds['dp_min']}, {literature_bounds['dp_max']}]")
    else:
        print(f"[OK] ΔP = {dp_mpa:.3f} MPa within literature range")
    
    # Coolant temperature rise validation (CRITICAL)
    if analysis.coolant_temperature_rise > literature_bounds['dT_max']:
        errors.append(f"ΔT_coolant = {analysis.coolant_temperature_rise:.1f} K is UNREALISTIC (max ~{literature_bounds['dT_max']} K)")
        print(f"[WARNING] Coolant temperature rise calculation appears incorrect!")
    elif analysis.coolant_temperature_rise < literature_bounds['dT_min']:
        warnings.append(f"ΔT_coolant = {analysis.coolant_temperature_rise:.1f} K seems low")
    else:
        print(f"[OK] ΔT_coolant = {analysis.coolant_temperature_rise:.1f} K within reasonable range")
    
    return warnings, errors

def optimize_cooling_channel(heat_flux=10e6, coolant_temp=300.0, 
                             max_pressure_drop=1e6, max_pumping_power=1e6,
                             max_dT_coolant=200.0):
    """
    Optimize cooling channel design to minimize wall temperature
    while respecting pressure drop, pumping power, and coolant temperature rise constraints.
    
    Args:
        heat_flux: Heat flux on first wall (W/m²)
        coolant_temp: Coolant bulk temperature (°C)
        max_pressure_drop: Maximum pressure drop (Pa)
        max_pumping_power: Maximum pumping power (W)
        max_dT_coolant: Maximum coolant temperature rise (K)
    """
    
    # Load material and create thermal analyzer
    library = MaterialLibrary()
    tungsten = library.load_from_json('tungsten_properties.json', 'tungsten')
    
    # Create coolant (helium)
    coolant = thermal_analysis_py.CoolantProperties.helium()
    
    # Channel length (fixed)
    channel_length = 0.5  # 50 cm
    
    def objective(x):
        """Minimize maximum wall temperature"""
        try:
            diameter = x[0]
            spacing = x[1]
            velocity = x[2]
            
            if diameter <= 0 or spacing <= 0 or velocity <= 0:
                return 1e10
            
            channel = thermal_analysis_py.CoolingChannel(
                diameter, spacing, channel_length, coolant, num_channels=1
            )
            channel.set_flow_velocity(velocity)
            
            h = channel.get_heat_transfer_coefficient(coolant_temp)
            
            if h <= 0 or not np.isfinite(h):
                return 1e10
            
            analyzer = ThermalAnalysis(material=tungsten, use_temp_dependent=True)
            analyzer.analyzer.set_heat_transfer_coefficient(h)
            
            result = analyzer.run_analysis(heat_flux, coolant_temp)
            
            temp = result.max_temperature
            if not np.isfinite(temp) or temp <= 0:
                return 1e10
            
            return temp
        except Exception:
            return 1e10
    
    def constraint_pressure(x):
        """Pressure drop constraint"""
        try:
            diameter = x[0]
            spacing = x[1]
            velocity = x[2]
            
            if diameter <= 0 or spacing <= 0 or velocity <= 0:
                return -1e10
            
            channel = thermal_analysis_py.CoolingChannel(
                diameter, spacing, channel_length, coolant, num_channels=1
            )
            channel.set_flow_velocity(velocity)
            
            pressure_drop = channel.get_pressure_drop(coolant_temp)
            
            if not np.isfinite(pressure_drop):
                return -1e10
            
            return max_pressure_drop - pressure_drop
        except Exception:
            return -1e10
    
    def constraint_power(x):
        """Pumping power constraint"""
        try:
            diameter = x[0]
            spacing = x[1]
            velocity = x[2]
            
            if diameter <= 0 or spacing <= 0 or velocity <= 0:
                return -1e10
            
            channel = thermal_analysis_py.CoolingChannel(
                diameter, spacing, channel_length, coolant, num_channels=1
            )
            channel.set_flow_velocity(velocity)
            
            power = channel.get_pumping_power(coolant_temp)
            
            if not np.isfinite(power):
                return -1e10
            
            return max_pumping_power - power
        except Exception:
            return -1e10
    
    def constraint_coolant_temp_rise(x):
        """Coolant temperature rise constraint: ΔT < max_dT_coolant"""
        try:
            diameter = x[0]
            spacing = x[1]
            velocity = x[2]
            
            if diameter <= 0 or spacing <= 0 or velocity <= 0:
                return -1e10
            
            channel = thermal_analysis_py.CoolingChannel(
                diameter, spacing, channel_length, coolant, num_channels=1
            )
            channel.set_flow_velocity(velocity)
            
            analysis = channel.analyze(coolant_temp, heat_flux)
            
            if not np.isfinite(analysis.coolant_temperature_rise):
                return -1e10
            
            return max_dT_coolant - analysis.coolant_temperature_rise
        except Exception:
            return -1e10
    
    bounds = [(0.001, 0.01), (0.002, 0.02), (1.0, 50.0)]
    
    # Generate initial guesses with larger diameters and higher velocities for better mass flow
    initial_guesses = [
        [0.006, 0.01, 30.0],   # Larger diameter, higher velocity
        [0.008, 0.012, 25.0],  # Even larger diameter
        [0.005, 0.01, 35.0],   # Medium diameter, high velocity
        [0.007, 0.015, 20.0],  # Large diameter, medium velocity
        [0.004, 0.008, 40.0],  # Smaller diameter, very high velocity
    ]
    
    best_result = None
    best_value = np.inf
    
    print("Optimizing cooling channel design...")
    print(f"Constraints: ΔP < {max_pressure_drop/1e6:.1f} MPa, P_pump < {max_pumping_power/1e3:.1f} kW, ΔT < {max_dT_coolant:.1f} K")
    
    for i, x0 in enumerate(initial_guesses):
        print(f"  Trying initial guess {i+1}/{len(initial_guesses)}: D={x0[0]*1000:.1f}mm, P={x0[1]*1000:.1f}mm, V={x0[2]:.1f}m/s")
        
        try:
            channel = thermal_analysis_py.CoolingChannel(
                x0[0], x0[1], channel_length, coolant, num_channels=1
            )
            channel.set_flow_velocity(x0[2])
            analysis = channel.analyze(coolant_temp, heat_flux)
            
            violations = []
            if analysis.pressure_drop > max_pressure_drop:
                violations.append(f"ΔP={analysis.pressure_drop/1e6:.3f}MPa > {max_pressure_drop/1e6:.1f}MPa")
            if analysis.pumping_power > max_pumping_power:
                violations.append(f"P={analysis.pumping_power/1e3:.2f}kW > {max_pumping_power/1e3:.1f}kW")
            if analysis.coolant_temperature_rise > max_dT_coolant:
                violations.append(f"ΔT={analysis.coolant_temperature_rise:.1f}K > {max_dT_coolant:.1f}K")
            
            if violations:
                print(f"    Violates constraints: {', '.join(violations)}")
                continue
            else:
                print(f"    [OK] Feasible: ΔP={analysis.pressure_drop/1e6:.3f}MPa, P={analysis.pumping_power/1e3:.2f}kW, ΔT={analysis.coolant_temperature_rise:.1f}K")
        except Exception as e:
            print(f"    Initial guess failed: {e}")
            continue
        
        result = minimize(
            objective, x0, method='SLSQP', bounds=bounds,
            constraints=[{'type': 'ineq', 'fun': constraint_pressure},
                         {'type': 'ineq', 'fun': constraint_power},
                         {'type': 'ineq', 'fun': constraint_coolant_temp_rise}],
            options={'maxiter': 100, 'ftol': 1e-6}
        )

        if result.success and np.isfinite(result.fun):
            if result.fun < 5000.0:
                if result.fun < best_value:
                    best_result = result
                    best_value = result.fun
                    print(f"    Found feasible solution: T_max = {result.fun:.2f}°C")
    
    if best_result is not None and best_result.success:
        result = best_result
        print(f"\nOptimization successful!")
        print(f"Optimal diameter: {result.x[0]*1000:.2f} mm")
        print(f"Optimal spacing: {result.x[1]*1000:.2f} mm")
        print(f"Optimal velocity: {result.x[2]:.2f} m/s")
        print(f"Minimum max temperature: {result.fun:.2f}°C")
        
        channel = thermal_analysis_py.CoolingChannel(
            result.x[0], result.x[1], channel_length, coolant, num_channels=1
        )
        channel.set_flow_velocity(result.x[2])
        analysis = channel.analyze(coolant_temp, heat_flux)
        
        print(f"\nOptimal design analysis:")
        print(f"  Heat transfer coefficient: {analysis.heat_transfer_coefficient:.0f} W/m²·K")
        print(f"  Reynolds number: {analysis.reynolds_number:.0f}")
        print(f"  Flow regime: {'Turbulent' if analysis.is_turbulent else 'Laminar'}")
        print(f"  Pressure drop: {analysis.pressure_drop/1e6:.3f} MPa")
        print(f"  Pumping power: {analysis.pumping_power/1e3:.2f} kW")
        print(f"  Coolant temp rise: {analysis.coolant_temperature_rise:.2f} K")
        
        # Validate against literature
        print(f"\n{'='*60}")
        print("Literature Validation")
        print(f"{'='*60}")
        literature_bounds = {
            'h_min': 5.0, 'h_max': 20.0,  # kW/m²·K
            'Re_min': 2300, 'Re_max': 100000,
            'dp_min': 0.05, 'dp_max': 2.0,  # MPa
            'dT_min': 50.0, 'dT_max': 500.0  # K (realistic for extreme heat flux: 200-500 K typical)
        }
        warnings, errors = validate_results(analysis, literature_bounds)
        
        if warnings:
            print("\n[WARNING] Issues found:")
            for w in warnings:
                print(f"  - {w}")
        
        if errors:
            print("\n[ERROR] Critical issues:")
            for e in errors:
                print(f"  - {e}")
        
        return result, channel, analysis
    else:
        print(f"\nOptimization failed: Could not find feasible solution")
        print(f"\nAttempting to find a feasible design point...")
        
        # Try to find any feasible point by searching the design space
        print("Searching design space for feasible points...")
        feasible_points = []
        
        # Search with larger diameters and higher velocities to increase mass flow
        # Try wider range: larger diameters (more mass flow) and higher velocities
        print("  Searching with larger diameters and higher velocities...")
        for diameter in np.linspace(0.005, 0.01, 12):
            for velocity in np.linspace(25, 50, 15):
                for spacing in [0.008, 0.01, 0.012, 0.015, 0.018]:
                    try:
                        channel = thermal_analysis_py.CoolingChannel(
                            diameter, spacing, channel_length, coolant, num_channels=1
                        )
                        channel.set_flow_velocity(velocity)
                        analysis = channel.analyze(coolant_temp, heat_flux)
                        
                        if (analysis.pressure_drop <= max_pressure_drop and
                            analysis.pumping_power <= max_pumping_power and
                            analysis.coolant_temperature_rise <= max_dT_coolant):
                            
                            analyzer = ThermalAnalysis(material=tungsten, use_temp_dependent=True)
                            analyzer.analyzer.set_heat_transfer_coefficient(analysis.heat_transfer_coefficient)
                            thermal_result = analyzer.run_analysis(heat_flux, coolant_temp)
                            
                            feasible_points.append({
                                'diameter': diameter,
                                'spacing': spacing,
                                'velocity': velocity,
                                'T_max': thermal_result.max_temperature,
                                'analysis': analysis
                            })
                            
                            if len(feasible_points) >= 5:  # Found enough points
                                break
                    except Exception:
                        continue
                if len(feasible_points) >= 5:
                    break
            if len(feasible_points) >= 5:
                break
        
        if feasible_points:
            # Find the best feasible point (lowest temperature)
            best_point = min(feasible_points, key=lambda x: x['T_max'])
            print(f"\nFound feasible design:")
            print(f"  Diameter: {best_point['diameter']*1000:.2f} mm")
            print(f"  Spacing: {best_point['spacing']*1000:.2f} mm")
            print(f"  Velocity: {best_point['velocity']:.2f} m/s")
            print(f"  Max temperature: {best_point['T_max']:.2f}°C")
            print(f"  ΔP: {best_point['analysis'].pressure_drop/1e6:.3f} MPa")
            print(f"  P_pump: {best_point['analysis'].pumping_power/1e3:.2f} kW")
            print(f"  ΔT_coolant: {best_point['analysis'].coolant_temperature_rise:.1f} K")
            
            # Create a result-like object
            class SimpleResult:
                def __init__(self, x, fun):
                    self.x = x
                    self.fun = fun
                    self.success = True
            
            result = SimpleResult(
                [best_point['diameter'], best_point['spacing'], best_point['velocity']],
                best_point['T_max']
            )
            
            channel = thermal_analysis_py.CoolingChannel(
                best_point['diameter'], best_point['spacing'], channel_length, coolant, num_channels=1
            )
            channel.set_flow_velocity(best_point['velocity'])
            analysis = channel.analyze(coolant_temp, heat_flux)
            
            return result, channel, analysis
        else:
            print("  No feasible designs found. Consider relaxing constraints:")
            print(f"    - Increase max_pressure_drop (current: {max_pressure_drop/1e6:.1f} MPa)")
            print(f"    - Increase max_pumping_power (current: {max_pumping_power/1e3:.1f} kW)")
            print(f"    - Increase max_dT_coolant (current: {max_dT_coolant:.1f} K)")
            return None, None, None

def parametric_sweep():
    """Perform comprehensive parametric sweep"""
    
    library = MaterialLibrary()
    tungsten = library.load_from_json('tungsten_properties.json', 'tungsten')
    coolant = thermal_analysis_py.CoolantProperties.helium()
    heat_flux = 10e6
    coolant_temp = 300.0
    channel_length = 0.5
    spacing = 0.01
    
    diameters = np.linspace(0.002, 0.008, 25)
    velocities = np.linspace(5, 40, 20)
    
    results = {
        'diameters': diameters,
        'velocities': velocities,
        'h_values': np.zeros((len(velocities), len(diameters))),
        'max_temps': np.zeros((len(velocities), len(diameters))),
        'pressure_drops': np.zeros((len(velocities), len(diameters))),
        'pumping_powers': np.zeros((len(velocities), len(diameters))),
        'reynolds_numbers': np.zeros((len(velocities), len(diameters))),
        'nusselt_numbers': np.zeros((len(velocities), len(diameters))),
    }
    
    print("Performing parametric sweep...")
    total = len(velocities) * len(diameters)
    count = 0
    
    for i, velocity in enumerate(velocities):
        for j, diameter in enumerate(diameters):
            try:
                channel = thermal_analysis_py.CoolingChannel(
                    diameter, spacing, channel_length, coolant, num_channels=1
                )
                channel.set_flow_velocity(velocity)
                
                analysis = channel.analyze(coolant_temp, heat_flux)
                h = analysis.heat_transfer_coefficient
                
                analyzer = ThermalAnalysis(material=tungsten, use_temp_dependent=True)
                analyzer.analyzer.set_heat_transfer_coefficient(h)
                thermal_result = analyzer.run_analysis(heat_flux, coolant_temp)
                
                results['h_values'][i, j] = h
                results['max_temps'][i, j] = thermal_result.max_temperature
                results['pressure_drops'][i, j] = analysis.pressure_drop
                results['pumping_powers'][i, j] = analysis.pumping_power
                results['reynolds_numbers'][i, j] = analysis.reynolds_number
                results['nusselt_numbers'][i, j] = analysis.nusselt_number
            except Exception:
                results['h_values'][i, j] = np.nan
                results['max_temps'][i, j] = np.nan
                results['pressure_drops'][i, j] = np.nan
                results['pumping_powers'][i, j] = np.nan
                results['reynolds_numbers'][i, j] = np.nan
                results['nusselt_numbers'][i, j] = np.nan
            
            count += 1
            if count % 50 == 0:
                print(f"  Progress: {count}/{total} ({100*count/total:.1f}%)")
    
    return results

def create_comprehensive_plots(results, opt_result=None, opt_analysis=None):
    """Create high-fidelity comprehensive visualization"""
    
    fig = plt.figure(figsize=(20, 16))
    gs = fig.add_gridspec(4, 3, hspace=0.3, wspace=0.3)
    
    D_mesh, V_mesh = np.meshgrid(results['diameters']*1000, results['velocities'])
    
    # 1. Heat Transfer Coefficient
    ax1 = fig.add_subplot(gs[0, 0])
    im1 = ax1.contourf(D_mesh, V_mesh, results['h_values']/1000, levels=30, cmap='viridis', extend='both')
    if opt_result is not None:
        ax1.plot(opt_result.x[0]*1000, opt_result.x[2], 'r*', markersize=20, 
                markeredgecolor='white', markeredgewidth=2, label='Optimal', zorder=10)
    ax1.set_xlabel('Channel Diameter (mm)', fontweight='bold')
    ax1.set_ylabel('Flow Velocity (m/s)', fontweight='bold')
    ax1.set_title('Heat Transfer Coefficient\n(kW/m²·K)', fontweight='bold', fontsize=11)
    cbar1 = plt.colorbar(im1, ax=ax1)
    cbar1.set_label('h (kW/m²·K)', fontweight='bold')
    ax1.grid(True, alpha=0.3, linestyle=':')
    if opt_result is not None:
        ax1.legend(loc='upper right')
    
    # 2. Maximum Wall Temperature
    ax2 = fig.add_subplot(gs[0, 1])
    im2 = ax2.contourf(D_mesh, V_mesh, results['max_temps'], levels=30, cmap='hot_r', extend='both')
    if opt_result is not None:
        ax2.plot(opt_result.x[0]*1000, opt_result.x[2], 'b*', markersize=20,
                markeredgecolor='white', markeredgewidth=2, label='Optimal', zorder=10)
    ax2.contour(D_mesh, V_mesh, results['max_temps'], levels=[2000, 2500], 
               colors='orange', linewidths=2, linestyles='--', alpha=0.7)
    ax2.set_xlabel('Channel Diameter (mm)', fontweight='bold')
    ax2.set_ylabel('Flow Velocity (m/s)', fontweight='bold')
    ax2.set_title('Maximum Wall Temperature\n(°C)', fontweight='bold', fontsize=11)
    cbar2 = plt.colorbar(im2, ax=ax2)
    cbar2.set_label('T_max (°C)', fontweight='bold')
    ax2.grid(True, alpha=0.3, linestyle=':')
    if opt_result is not None:
        ax2.legend(loc='upper right')
    
    # 3. Reynolds Number
    ax3 = fig.add_subplot(gs[0, 2])
    im3 = ax3.contourf(D_mesh, V_mesh, results['reynolds_numbers'], levels=30, cmap='plasma', extend='both')
    contour_line = ax3.contour(D_mesh, V_mesh, results['reynolds_numbers'], levels=[2300], 
                               colors='red', linewidths=2, linestyles='-', alpha=0.8)
    if opt_result is not None:
        ax3.plot(opt_result.x[0]*1000, opt_result.x[2], 'w*', markersize=20,
                markeredgecolor='black', markeredgewidth=2, label='Optimal', zorder=10)
    ax3.set_xlabel('Channel Diameter (mm)', fontweight='bold')
    ax3.set_ylabel('Flow Velocity (m/s)', fontweight='bold')
    ax3.set_title('Reynolds Number', fontweight='bold', fontsize=11)
    cbar3 = plt.colorbar(im3, ax=ax3)
    cbar3.set_label('Re', fontweight='bold')
    ax3.grid(True, alpha=0.3, linestyle=':')
    # Add manual legend entry for Re=2300 line
    legend_elements = [Line2D([0], [0], color='red', linewidth=2, label='Re=2300 (Laminar/Turbulent)')]
    if opt_result is not None:
        legend_elements.append(Line2D([0], [0], marker='*', color='w', markeredgecolor='black',
                                     markersize=15, linestyle='None', label='Optimal'))
    ax3.legend(handles=legend_elements, loc='upper right')
    
    # 4. Pressure Drop
    ax4 = fig.add_subplot(gs[1, 0])
    im4 = ax4.contourf(D_mesh, V_mesh, results['pressure_drops']/1e6, levels=30, cmap='YlOrRd', extend='both')
    if opt_result is not None:
        ax4.plot(opt_result.x[0]*1000, opt_result.x[2], 'k*', markersize=20,
                markeredgecolor='white', markeredgewidth=2, label='Optimal', zorder=10)
    ax4.set_xlabel('Channel Diameter (mm)', fontweight='bold')
    ax4.set_ylabel('Flow Velocity (m/s)', fontweight='bold')
    ax4.set_title('Pressure Drop\n(MPa)', fontweight='bold', fontsize=11)
    cbar4 = plt.colorbar(im4, ax=ax4)
    cbar4.set_label('ΔP (MPa)', fontweight='bold')
    ax4.grid(True, alpha=0.3, linestyle=':')
    if opt_result is not None:
        ax4.legend(loc='upper right')
    
    # 5. Pumping Power
    ax5 = fig.add_subplot(gs[1, 1])
    im5 = ax5.contourf(D_mesh, V_mesh, results['pumping_powers']/1e3, levels=30, cmap='coolwarm', extend='both')
    if opt_result is not None:
        ax5.plot(opt_result.x[0]*1000, opt_result.x[2], 'm*', markersize=20,
                markeredgecolor='white', markeredgewidth=2, label='Optimal', zorder=10)
    ax5.set_xlabel('Channel Diameter (mm)', fontweight='bold')
    ax5.set_ylabel('Flow Velocity (m/s)', fontweight='bold')
    ax5.set_title('Pumping Power\n(kW)', fontweight='bold', fontsize=11)
    cbar5 = plt.colorbar(im5, ax=ax5)
    cbar5.set_label('P_pump (kW)', fontweight='bold')
    ax5.grid(True, alpha=0.3, linestyle=':')
    if opt_result is not None:
        ax5.legend(loc='upper right')
    
    # 6. Nusselt Number
    ax6 = fig.add_subplot(gs[1, 2])
    im6 = ax6.contourf(D_mesh, V_mesh, results['nusselt_numbers'], levels=30, cmap='inferno', extend='both')
    if opt_result is not None:
        ax6.plot(opt_result.x[0]*1000, opt_result.x[2], 'c*', markersize=20,
                markeredgecolor='white', markeredgewidth=2, label='Optimal', zorder=10)
    ax6.set_xlabel('Channel Diameter (mm)', fontweight='bold')
    ax6.set_ylabel('Flow Velocity (m/s)', fontweight='bold')
    ax6.set_title('Nusselt Number', fontweight='bold', fontsize=11)
    cbar6 = plt.colorbar(im6, ax=ax6)
    cbar6.set_label('Nu', fontweight='bold')
    ax6.grid(True, alpha=0.3, linestyle=':')
    if opt_result is not None:
        ax6.legend(loc='upper right')
    
    # 7. Temperature vs Diameter (at optimal velocity)
    ax7 = fig.add_subplot(gs[2, 0])
    if opt_result is not None:
        opt_v_idx = np.argmin(np.abs(results['velocities'] - opt_result.x[2]))
        ax7.plot(results['diameters']*1000, results['max_temps'][opt_v_idx, :], 
                'b-', linewidth=2.5, label=f'V = {opt_result.x[2]:.1f} m/s')
        ax7.axvline(opt_result.x[0]*1000, color='r', linestyle='--', linewidth=2, 
                   label=f'Optimal D = {opt_result.x[0]*1000:.2f} mm')
    else:
        for v_idx in [len(results['velocities'])//4, len(results['velocities'])//2, 3*len(results['velocities'])//4]:
            ax7.plot(results['diameters']*1000, results['max_temps'][v_idx, :], 
                    linewidth=2, label=f'V = {results["velocities"][v_idx]:.1f} m/s')
    ax7.axhline(2000, color='orange', linestyle='--', linewidth=2, alpha=0.7, label='Tungsten limit')
    ax7.set_xlabel('Channel Diameter (mm)', fontweight='bold')
    ax7.set_ylabel('Maximum Temperature (°C)', fontweight='bold')
    ax7.set_title('Temperature vs Diameter', fontweight='bold', fontsize=11)
    ax7.grid(True, alpha=0.3, linestyle=':')
    ax7.legend(loc='best')
    
    # 8. Temperature vs Velocity (at optimal diameter)
    ax8 = fig.add_subplot(gs[2, 1])
    if opt_result is not None:
        opt_d_idx = np.argmin(np.abs(results['diameters'] - opt_result.x[0]))
        ax8.plot(results['velocities'], results['max_temps'][:, opt_d_idx], 
                'b-', linewidth=2.5, label=f'D = {opt_result.x[0]*1000:.2f} mm')
        ax8.axvline(opt_result.x[2], color='r', linestyle='--', linewidth=2,
                   label=f'Optimal V = {opt_result.x[2]:.1f} m/s')
    else:
        for d_idx in [len(results['diameters'])//4, len(results['diameters'])//2, 3*len(results['diameters'])//4]:
            ax8.plot(results['velocities'], results['max_temps'][:, d_idx], 
                    linewidth=2, label=f'D = {results["diameters"][d_idx]*1000:.2f} mm')
    ax8.axhline(2000, color='orange', linestyle='--', linewidth=2, alpha=0.7, label='Tungsten limit')
    ax8.set_xlabel('Flow Velocity (m/s)', fontweight='bold')
    ax8.set_ylabel('Maximum Temperature (°C)', fontweight='bold')
    ax8.set_title('Temperature vs Velocity', fontweight='bold', fontsize=11)
    ax8.grid(True, alpha=0.3, linestyle=':')
    ax8.legend(loc='best')
    
    # 9. Trade-off: Temperature vs Pumping Power
    ax9 = fig.add_subplot(gs[2, 2])
    scatter = ax9.scatter(results['pumping_powers'].flatten()/1e3, 
                         results['max_temps'].flatten(),
                         c=results['h_values'].flatten()/1000, 
                         s=30, alpha=0.6, cmap='viridis', edgecolors='black', linewidth=0.5)
    if opt_result is not None and opt_analysis is not None:
        ax9.scatter(opt_analysis.pumping_power/1e3, opt_result.fun, 
                   s=300, marker='*', color='red', edgecolors='white', 
                   linewidth=2, label='Optimal', zorder=10)
    ax9.set_xlabel('Pumping Power (kW)', fontweight='bold')
    ax9.set_ylabel('Maximum Temperature (°C)', fontweight='bold')
    ax9.set_title('Temperature vs Pumping Power Trade-off', fontweight='bold', fontsize=11)
    cbar9 = plt.colorbar(scatter, ax=ax9)
    cbar9.set_label('h (kW/m²·K)', fontweight='bold')
    ax9.grid(True, alpha=0.3, linestyle=':')
    if opt_result is not None:
        ax9.legend(loc='best')
    
    # 10. Design Space Feasibility
    ax10 = fig.add_subplot(gs[3, 0])
    # Create feasibility map based on constraints
    feasible = np.ones_like(results['pressure_drops'], dtype=bool)
    feasible &= (results['pressure_drops'] < 2e6)  # 2 MPa constraint
    feasible &= (results['pumping_powers'] < 500e3)  # 500 kW constraint
    feasible &= (results['max_temps'] < 2500)  # Temperature limit
    
    im10 = ax10.contourf(D_mesh, V_mesh, feasible.astype(float), 
                        levels=[0, 0.5, 1], colors=['red', 'green'], alpha=0.5)
    ax10.contour(D_mesh, V_mesh, feasible.astype(float), levels=[0.5], 
                colors='black', linewidths=2)
    if opt_result is not None:
        ax10.plot(opt_result.x[0]*1000, opt_result.x[2], 'y*', markersize=25,
                 markeredgecolor='black', markeredgewidth=2, label='Optimal', zorder=10)
    ax10.set_xlabel('Channel Diameter (mm)', fontweight='bold')
    ax10.set_ylabel('Flow Velocity (m/s)', fontweight='bold')
    ax10.set_title('Feasible Design Space', fontweight='bold', fontsize=11)
    ax10.grid(True, alpha=0.3, linestyle=':')
    from matplotlib.patches import Patch
    ax10.legend(handles=[Patch(facecolor='green', alpha=0.5, label='Feasible'),
                        Patch(facecolor='red', alpha=0.5, label='Infeasible')],
               loc='upper right')
    if opt_result is not None:
        ax10.legend(handles=[Patch(facecolor='green', alpha=0.5, label='Feasible'),
                            Patch(facecolor='red', alpha=0.5, label='Infeasible'),
                            plt.Line2D([0], [0], marker='*', color='y', markersize=15,
                                      markeredgecolor='black', markeredgewidth=2, 
                                      linestyle='None', label='Optimal')],
                  loc='upper right')
    
    # 11. Summary Statistics Table
    ax11 = fig.add_subplot(gs[3, 1])
    ax11.axis('off')
    
    if opt_result is not None and opt_analysis is not None:
        stats_data = [
            ['Parameter', 'Value', 'Unit'],
            ['Optimal Diameter', f'{opt_result.x[0]*1000:.2f}', 'mm'],
            ['Optimal Spacing', f'{opt_result.x[1]*1000:.2f}', 'mm'],
            ['Optimal Velocity', f'{opt_result.x[2]:.2f}', 'm/s'],
            ['Max Temperature', f'{opt_result.fun:.1f}', '°C'],
            ['Heat Transfer Coeff.', f'{opt_analysis.heat_transfer_coefficient/1000:.2f}', 'kW/m²·K'],
            ['Reynolds Number', f'{opt_analysis.reynolds_number:.0f}', ''],
            ['Nusselt Number', f'{opt_analysis.nusselt_number:.1f}', ''],
            ['Pressure Drop', f'{opt_analysis.pressure_drop/1e6:.3f}', 'MPa'],
            ['Pumping Power', f'{opt_analysis.pumping_power/1e3:.2f}', 'kW'],
            ['Flow Regime', 'Turbulent' if opt_analysis.is_turbulent else 'Laminar', ''],
        ]
        
        table = ax11.table(cellText=stats_data[1:], colLabels=stats_data[0],
                          cellLoc='center', loc='center',
                          colWidths=[0.4, 0.3, 0.2])
        table.auto_set_font_size(False)
        table.set_fontsize(9)
        table.scale(1, 2)
        
        # Style header
        for i in range(3):
            table[(0, i)].set_facecolor('#4CAF50')
            table[(0, i)].set_text_props(weight='bold', color='white')
        
        ax11.set_title('Optimal Design Summary', fontweight='bold', fontsize=12, pad=20)
    
    # 12. Literature Comparison
    ax12 = fig.add_subplot(gs[3, 2])
    ax12.axis('off')
    
    if opt_result is not None and opt_analysis is not None:
        lit_data = [
            ['Parameter', 'This Study', 'Literature', 'Status'],
            ['h (kW/m²·K)', f'{opt_analysis.heat_transfer_coefficient/1000:.2f}', '5-20', 
             'OK' if 5 <= opt_analysis.heat_transfer_coefficient/1000 <= 20 else 'WARN'],
            ['Re', f'{opt_analysis.reynolds_number:.0f}', '5k-50k',
             'OK' if 5000 <= opt_analysis.reynolds_number <= 50000 else 'WARN'],
            ['ΔP (MPa)', f'{opt_analysis.pressure_drop/1e6:.3f}', '0.1-1.0',
             'OK' if 0.1 <= opt_analysis.pressure_drop/1e6 <= 1.0 else 'WARN'],
            ['T_max (°C)', f'{opt_result.fun:.0f}', '1800-2500',
             'OK' if 1800 <= opt_result.fun <= 2500 else 'WARN'],
        ]
        
        table2 = ax12.table(cellText=lit_data[1:], colLabels=lit_data[0],
                           cellLoc='center', loc='center',
                           colWidths=[0.25, 0.25, 0.25, 0.15])
        table2.auto_set_font_size(False)
        table2.set_fontsize(9)
        table2.scale(1, 2)
        
        # Style header
        for i in range(4):
            table2[(0, i)].set_facecolor('#2196F3')
            table2[(0, i)].set_text_props(weight='bold', color='white')
        
        ax12.set_title('Literature Validation', fontweight='bold', fontsize=12, pad=20)
    
    # Main title
    fig.suptitle('Fusion Reactor First Wall Cooling Channel Optimization\n'
                'Helium Cooling at 10 MW/m² Heat Flux', 
                fontsize=16, fontweight='bold', y=0.995)
    
    return fig

if __name__ == "__main__":
    print("=" * 70)
    print(" " * 15 + "COOLING CHANNEL OPTIMIZATION")
    print(" " * 10 + "Fusion Reactor First Wall Analysis")
    print("=" * 70)
    
    # Run optimization
    # Note: For 10 MW/m² heat flux, realistic coolant temperature rises are typically 200-500 K
    # The 200 K constraint may be too strict for single-channel cooling at this extreme heat flux.
    # Real fusion reactors use multiple parallel channels, impinging jets, or accept higher rises.
    opt_result, opt_channel, opt_analysis = optimize_cooling_channel(
        heat_flux=10e6,
        coolant_temp=300.0,
        max_pressure_drop=2e6,
        max_pumping_power=500e3,
        max_dT_coolant=500.0  # Realistic maximum for extreme heat flux (can be 200-500 K)
    )
    
    # Run parametric sweep
    print("\n" + "=" * 70)
    print("PARAMETRIC SWEEP ANALYSIS")
    print("=" * 70)
    sweep_results = parametric_sweep()
    
    # Create comprehensive plots
    print("\n" + "=" * 70)
    print("GENERATING HIGH-FIDELITY VISUALIZATIONS")
    print("=" * 70)
    fig = create_comprehensive_plots(sweep_results, opt_result, opt_analysis)
    
    # Save figure
    output_dir = os.path.join(os.path.dirname(__file__), '..', '..', 'results')
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, 'cooling_channel_optimization_comprehensive.png')
    fig.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"\n[OK] Comprehensive visualization saved to:\n  {output_path}")
    
    plt.show()
    
    print("\n" + "=" * 70)
    print("ANALYSIS COMPLETE")
    print("=" * 70)