"""
Kabuki Test Case: Comprehensive Material Selection Study for Fusion Reactor First Walls

This comprehensive test case performs a parametric study comparing material selection
for fusion reactor first wall applications. It exercises all built functionality:

- Steady-state thermal analysis
- Transient thermal analysis (startup/shutdown)
- Neutron damage modeling
- Cooling channel optimization
- Uncertainty quantification
- Integrated lifetime predictions

Materials compared:
- Tungsten (high-temperature, high-flux applications)
- Ferritic-Martensitic Steel (structural components)
- SiC/SiC Composite (low-activation alternative)

The test generates high-fidelity visualizations and comprehensive results for
material selection guidance in fusion reactor design.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from thermal_analysis import ThermalAnalysis, MaterialLibrary, NeutronDamageModel
from uncertainty_quantification import UncertaintyQuantification
import thermal_analysis_py
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Patch
from matplotlib.colors import LinearSegmentedColormap
from mpl_toolkits.mplot3d import Axes3D
from scipy.optimize import minimize
import pandas as pd
import warnings

# Set style for professional plots
plt.style.use('seaborn-v0_8-darkgrid')
plt.rcParams['figure.facecolor'] = 'white'
plt.rcParams['axes.facecolor'] = 'white'
plt.rcParams['font.size'] = 10
plt.rcParams['axes.labelsize'] = 11
plt.rcParams['axes.titlesize'] = 12
plt.rcParams['xtick.labelsize'] = 9
plt.rcParams['ytick.labelsize'] = 9
plt.rcParams['legend.fontsize'] = 9
plt.rcParams['savefig.dpi'] = 300
plt.rcParams['figure.dpi'] = 150

# Material-specific colors
MATERIAL_COLORS = {
    'tungsten': '#FF6B35',  # Orange-red
    'ferritic_martensitic_steel': '#004E89',  # Blue
    'eurofer97': '#1A659E',  # Lighter blue
    'sic_sic_composite': '#06A77D'  # Green
}

MATERIAL_LABELS = {
    'tungsten': 'Tungsten',
    'ferritic_martensitic_steel': 'Ferritic-Martensitic Steel',
    'eurofer97': 'EUROFER97',
    'sic_sic_composite': 'SiC/SiC Composite'
}

# Material temperature limits (°C)
MATERIAL_TEMP_LIMITS = {
    'tungsten': 2500.0,
    'ferritic_martensitic_steel': 800.0,
    'eurofer97': 800.0,
    'sic_sic_composite': 1500.0
}

# Material-specific maximum heat flux (MW/m²) - calculated based on thermal conductivity
# For steel: k~30 W/m·K, limit ~800°C, thickness 0.01m, h=11 kW/m²·K
# T_max = T_coolant + (q/h) + (q*thickness)/k
# 800 = 300 + (q/11000) + (q*0.01)/30
# Solving: q ≈ 1.5 MW/m² for steel to stay below 800°C
# For SiC: k~50 W/m·K, limit ~1500°C
# 1500 = 300 + (q/11000) + (q*0.01)/50
# Solving: q ≈ 3.0 MW/m² for SiC to stay below 1500°C
MATERIAL_MAX_HEAT_FLUX = {
    'tungsten': 15.0,  # Can handle up to 15 MW/m² (k~170 W/m·K)
    'ferritic_martensitic_steel': 1.5,  # Limited to ~1.5 MW/m² (k~30 W/m·K, limit 800°C)
    'eurofer97': 1.5,  # Same as steel
    'sic_sic_composite': 3.0  # Limited to ~3.0 MW/m² (k~50 W/m·K, limit 1500°C)
}

def load_materials(library):
    """Load all available materials from JSON files."""
    materials = {}
    
    # Load tungsten
    try:
        materials['tungsten'] = library.load_from_json('tungsten_properties.json', 'tungsten')
        print(f"✓ Loaded: {materials['tungsten'].get_material_name()}")
    except Exception as e:
        print(f"✗ Failed to load tungsten: {e}")
    
    # Load steel
    try:
        materials['ferritic_martensitic_steel'] = library.load_from_json(
            'steel_properties.json', 'ferritic_martensitic_steel'
        )
        print(f"✓ Loaded: {materials['ferritic_martensitic_steel'].get_material_name()}")
    except Exception as e:
        print(f"✗ Failed to load ferritic_martensitic_steel: {e}")
    
    # Load SiC composite
    try:
        materials['sic_sic_composite'] = library.load_from_json(
            'sic_composite_properties.json', 'sic_sic_composite'
        )
        print(f"✓ Loaded: {materials['sic_sic_composite'].get_material_name()}")
    except Exception as e:
        print(f"✗ Failed to load SiC composite: {e}")
    
    return materials

def steady_state_thermal_comparison(materials, heat_fluxes, coolant_temp=300.0, h=11000.0):
    """
    Compare steady-state thermal performance across materials and heat flux range.
    
    Returns:
        Dictionary with results for each material
    """
    print("\n" + "="*80)
    print("STEADY-STATE THERMAL ANALYSIS COMPARISON")
    print("="*80)
    
    results = {}
    
    for mat_name, material in materials.items():
        print(f"\nAnalyzing {MATERIAL_LABELS.get(mat_name, mat_name)}...")
        results[mat_name] = {
            'heat_fluxes': [],
            'max_temperatures': [],
            'back_surface_temps': [],
            'temperature_drops': [],
            'converged': []
        }
        
        analyzer = ThermalAnalysis(material=material, h=h, thickness=0.01, use_temp_dependent=True)
        
        # Get material's valid temperature range
        mat_T_max_K = material.get_max_temperature()  # Kelvin
        mat_T_max_C = mat_T_max_K - 273.15  # Celsius
        material_limit = MATERIAL_TEMP_LIMITS.get(mat_name, mat_T_max_C)
        max_heat_flux = MATERIAL_MAX_HEAT_FLUX.get(mat_name, 15.0) * 1e6  # Convert to W/m²
        
        for q in heat_fluxes:
            # Skip heat fluxes beyond material capability
            if q > max_heat_flux:
                print(f"  ⚠ Heat flux {q/1e6:.1f} MW/m²: Exceeds material capability (max {max_heat_flux/1e6:.1f} MW/m²) - skipping")
                results[mat_name]['heat_fluxes'].append(q)
                results[mat_name]['max_temperatures'].append(np.nan)
                results[mat_name]['back_surface_temps'].append(np.nan)
                results[mat_name]['temperature_drops'].append(np.nan)
                results[mat_name]['converged'].append(False)
                continue
            try:
                result = analyzer.run_analysis(heat_flux=q, coolant_temp=coolant_temp)
                
                # Validate result is reasonable
                if not result.converged:
                    print(f"  ⚠ Heat flux {q/1e6:.1f} MW/m²: Solver did not converge")
                
                # Check if temperature exceeds material limit or valid range
                # Material properties are only valid up to mat_T_max_C, so results beyond that are unreliable
                if result.max_temperature > mat_T_max_C * 1.1:  # 10% margin for property range
                    print(f"  ✗ Heat flux {q/1e6:.1f} MW/m²: T_max = {result.max_temperature:.1f}°C (EXCEEDS PROPERTY RANGE: {mat_T_max_C:.0f}°C - UNRELIABLE)")
                    results[mat_name]['heat_fluxes'].append(q)
                    results[mat_name]['max_temperatures'].append(np.nan)
                    results[mat_name]['back_surface_temps'].append(np.nan)
                    results[mat_name]['temperature_drops'].append(np.nan)
                    results[mat_name]['converged'].append(False)
                    continue
                elif result.max_temperature > material_limit:
                    print(f"  ⚠ Heat flux {q/1e6:.1f} MW/m²: T_max = {result.max_temperature:.1f}°C (EXCEEDS OPERATING LIMIT: {material_limit:.0f}°C)")
                elif result.max_temperature < 0 or result.max_temperature > 5000:
                    print(f"  ✗ Heat flux {q/1e6:.1f} MW/m²: T_max = {result.max_temperature:.1f}°C (UNREALISTIC - skipping)")
                    results[mat_name]['heat_fluxes'].append(q)
                    results[mat_name]['max_temperatures'].append(np.nan)
                    results[mat_name]['back_surface_temps'].append(np.nan)
                    results[mat_name]['temperature_drops'].append(np.nan)
                    results[mat_name]['converged'].append(False)
                    continue
                else:
                    print(f"  ✓ Heat flux {q/1e6:.1f} MW/m²: T_max = {result.max_temperature:.1f}°C")
                
                results[mat_name]['heat_fluxes'].append(q)
                results[mat_name]['max_temperatures'].append(result.max_temperature)
                results[mat_name]['back_surface_temps'].append(result.back_surface_temp)
                results[mat_name]['temperature_drops'].append(result.temperature_drop)
                results[mat_name]['converged'].append(result.converged)
                
            except Exception as e:
                print(f"  ✗ Heat flux {q/1e6:.1f} MW/m²: Failed - {e}")
                results[mat_name]['heat_fluxes'].append(q)
                results[mat_name]['max_temperatures'].append(np.nan)
                results[mat_name]['back_surface_temps'].append(np.nan)
                results[mat_name]['temperature_drops'].append(np.nan)
                results[mat_name]['converged'].append(False)
    
    return results

def transient_analysis_comparison(materials, heat_flux=10e6, coolant_temp=300.0, h=11000.0):
    """
    Compare transient behavior (startup/shutdown) across materials.
    
    Returns:
        Dictionary with transient results for each material
    """
    print("\n" + "="*80)
    print("TRANSIENT THERMAL ANALYSIS COMPARISON")
    print("="*80)
    
    results = {}
    
    for mat_name, material in materials.items():
        print(f"\nAnalyzing {MATERIAL_LABELS.get(mat_name, mat_name)}...")
        
        # Check if material has required properties for transient analysis
        if not material.has_specific_heat() or not material.has_density():
            print(f"  ⚠ Material missing cp or ρ - skipping transient analysis")
            results[mat_name] = None
            continue
        
        # Use material-appropriate heat flux
        max_q = MATERIAL_MAX_HEAT_FLUX.get(mat_name, 10.0) * 1e6
        use_heat_flux = min(heat_flux, max_q * 0.8)  # 80% of max for safety
        if use_heat_flux < heat_flux:
            print(f"  Using reduced heat flux: {use_heat_flux/1e6:.1f} MW/m² (material limit: {max_q/1e6:.1f} MW/m²)")
        
        # Check if material can handle this heat flux at all
        mat_T_max_C = material.get_max_temperature() - 273.15
        material_limit = MATERIAL_TEMP_LIMITS.get(mat_name, mat_T_max_C)
        
        # Quick check: estimate if this will exceed limits
        # Rough estimate: T_max ≈ T_coolant + (q/h) + (q*thickness)/k_avg
        # Use average k from material properties
        k_avg = material.thermal_conductivity_celsius(500.0)  # Use mid-range estimate
        est_T_max = coolant_temp + (use_heat_flux / h) + (use_heat_flux * 0.01 / k_avg)
        if est_T_max > material_limit * 1.2:  # 20% margin
            print(f"  ⚠ Estimated temperature {est_T_max:.0f}°C exceeds material limit {material_limit:.0f}°C - skipping transient analysis")
            results[mat_name] = None
            continue
        
        analyzer = ThermalAnalysis(material=material, h=h, thickness=0.01, use_temp_dependent=True)
        
        try:
            # Startup analysis
            print("  Running startup analysis...")
            startup_result = analyzer.run_startup(
                initial_temp=300.0,
                heat_flux=use_heat_flux,
                coolant_temp=coolant_temp,
                total_time=100.0
            )
            
            # Shutdown analysis (start from steady-state)
            print("  Running shutdown analysis...")
            # First get steady-state temperature
            steady_result = analyzer.run_analysis(heat_flux=use_heat_flux, coolant_temp=coolant_temp)
            
            # Validate steady-state temperature is reasonable
            if steady_result.max_temperature > material_limit * 1.2:  # 20% margin
                print(f"  ⚠ Steady-state temperature {steady_result.max_temperature:.1f}°C exceeds material limit {material_limit:.0f}°C - skipping shutdown")
                results[mat_name] = {
                    'startup': startup_result,
                    'shutdown': None,
                    'steady_state_temp': steady_result.max_temperature
                }
                continue
            
            shutdown_result = analyzer.run_shutdown(
                initial_temp=steady_result.max_temperature,
                coolant_temp=coolant_temp,
                total_time=200.0
            )
            
            results[mat_name] = {
                'startup': startup_result,
                'shutdown': shutdown_result,
                'steady_state_temp': steady_result.max_temperature
            }
            
            print(f"  ✓ Startup: Final T = {startup_result.max_temperature_history[-1]:.1f}°C")
            print(f"  ✓ Shutdown: Final T = {shutdown_result.max_temperature_history[-1]:.1f}°C")
            
        except Exception as e:
            print(f"  ✗ Transient analysis failed: {e}")
            results[mat_name] = None
    
    return results

def neutron_damage_comparison(materials, neutron_flux=1e18, exposure_times_years=[0.5, 1.0, 2.0, 5.0]):
    """
    Compare neutron damage resistance across materials.
    
    Returns:
        Dictionary with damage results for each material
    """
    print("\n" + "="*80)
    print("NEUTRON DAMAGE ANALYSIS COMPARISON")
    print("="*80)
    
    results = {}
    
    # Create damage models for each material
    damage_models = {}
    damage_models['tungsten'] = NeutronDamageModel.tungsten()
    
    # Steel damage model (if available)
    try:
        damage_models['ferritic_martensitic_steel'] = NeutronDamageModel.steel()
    except:
        print("  ⚠ Steel damage model not available, using tungsten model as proxy")
        damage_models['ferritic_martensitic_steel'] = NeutronDamageModel.tungsten()
    
    # SiC composite - use tungsten model as proxy (would need custom model)
    damage_models['sic_sic_composite'] = NeutronDamageModel.tungsten()
    
    for mat_name in materials.keys():
        print(f"\nAnalyzing {MATERIAL_LABELS.get(mat_name, mat_name)}...")
        
        if mat_name not in damage_models:
            results[mat_name] = None
            continue
        
        model = damage_models[mat_name]
        results[mat_name] = {
            'exposure_times': [],
            'dpa_values': [],
            'k_reductions': [],
            'swelling': [],
            'embrittlement': [],
            'lifetime_years': model.predict_lifetime(neutron_flux) / (365.25 * 24 * 3600)
        }
        
        for t_years in exposure_times_years:
            exposure_time = t_years * 365.25 * 24 * 3600  # seconds
            damage_result = model.calculate_damage(neutron_flux, exposure_time)
            
            results[mat_name]['exposure_times'].append(t_years)
            results[mat_name]['dpa_values'].append(damage_result.dpa)
            results[mat_name]['k_reductions'].append(damage_result.thermal_conductivity_reduction)
            results[mat_name]['swelling'].append(damage_result.swelling_strain)
            results[mat_name]['embrittlement'].append(damage_result.embrittlement_factor)
        
        print(f"  Lifetime @ {neutron_flux:.2e} n/m²·s: {results[mat_name]['lifetime_years']:.2f} years")
        print(f"  DPA after 1 year: {results[mat_name]['dpa_values'][1]:.2f}")
        print(f"  k/k0 after 1 year: {results[mat_name]['k_reductions'][1]:.3f}")
    
    return results

def find_feasible_design(material, heat_flux, coolant_temp, coolant, channel_length,
                        max_pressure_drop, max_pumping_power, max_dT_coolant):
    """Helper function to find a feasible cooling design with relaxed constraints."""
    # Search design space for feasible points
    for diameter in np.linspace(0.005, 0.01, 10):
        for velocity in np.linspace(20, 50, 10):
            for spacing in [0.008, 0.01, 0.012, 0.015]:
                try:
                    channel = thermal_analysis_py.CoolingChannel(
                        diameter, spacing, channel_length, coolant, num_channels=1
                    )
                    channel.set_flow_velocity(velocity)
                    analysis = channel.analyze(coolant_temp, heat_flux)
                    
                    if (analysis.pressure_drop <= max_pressure_drop and
                        analysis.pumping_power <= max_pumping_power and
                        analysis.coolant_temperature_rise <= max_dT_coolant):
                        
                        analyzer = ThermalAnalysis(material=material, use_temp_dependent=True)
                        analyzer.analyzer.set_heat_transfer_coefficient(analysis.heat_transfer_coefficient)
                        thermal_result = analyzer.run_analysis(heat_flux, coolant_temp)
                        
                        return {
                            'diameter': diameter,
                            'spacing': spacing,
                            'velocity': velocity,
                            'max_temperature': thermal_result.max_temperature
                        }, channel, analysis
                except:
                    continue
    return None, None, None

def cooling_optimization_comparison(materials, heat_flux=10e6, coolant_temp=300.0,
                                   max_pressure_drop=2e6, max_pumping_power=500e3, max_dT_coolant=500.0):
    """
    Compare optimal cooling channel designs for each material.
    
    Returns:
        Dictionary with optimization results for each material
    """
    print("\n" + "="*80)
    print("COOLING CHANNEL OPTIMIZATION COMPARISON")
    print("="*80)
    
    results = {}
    coolant = thermal_analysis_py.CoolantProperties.helium()
    channel_length = 0.5  # 50 cm
    
    def objective(x, material, h_target):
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
            
            analyzer = ThermalAnalysis(material=material, use_temp_dependent=True)
            analyzer.analyzer.set_heat_transfer_coefficient(h)
            
            result = analyzer.run_analysis(heat_flux, coolant_temp)
            
            temp = result.max_temperature
            if not np.isfinite(temp) or temp <= 0:
                return 1e10
            
            return temp
        except Exception:
            return 1e10
    
    def constraint_pressure(x, coolant, channel_length):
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
    
    def constraint_power(x, coolant, channel_length):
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
    
    def constraint_coolant_temp_rise(x, coolant, channel_length, heat_flux, coolant_temp):
        """Coolant temperature rise constraint"""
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
    
    for mat_name, material in materials.items():
        print(f"\nOptimizing for {MATERIAL_LABELS.get(mat_name, mat_name)}...")
        
        bounds = [(0.001, 0.01), (0.002, 0.02), (1.0, 50.0)]
        initial_guesses = [
            [0.006, 0.01, 30.0],
            [0.008, 0.012, 25.0],
            [0.005, 0.01, 35.0],
        ]
        
        best_result = None
        best_value = np.inf
        optimization_errors = []
        
        for x0 in initial_guesses:
            try:
                result = minimize(
                    lambda x: objective(x, material, None),
                    x0,
                    method='SLSQP',
                    bounds=bounds,
                    constraints=[
                        {'type': 'ineq', 'fun': lambda x: constraint_pressure(x, coolant, channel_length)},
                        {'type': 'ineq', 'fun': lambda x: constraint_power(x, coolant, channel_length)},
                        {'type': 'ineq', 'fun': lambda x: constraint_coolant_temp_rise(x, coolant, channel_length, heat_flux, coolant_temp)}
                    ],
                    options={'maxiter': 50, 'ftol': 1e-6}
                )
                
                if result.success and result.fun < best_value and result.fun < 5000.0:
                    best_result = result
                    best_value = result.fun
                elif not result.success:
                    optimization_errors.append(f"Initial guess {x0}: {result.message}")
            except Exception as e:
                optimization_errors.append(f"Initial guess {x0}: {str(e)}")
                continue
        
        if best_result is not None and best_result.success:
            # Analyze optimal design
            channel = thermal_analysis_py.CoolingChannel(
                best_result.x[0], best_result.x[1], channel_length, coolant, num_channels=1
            )
            channel.set_flow_velocity(best_result.x[2])
            analysis = channel.analyze(coolant_temp, heat_flux)
            
            results[mat_name] = {
                'diameter': best_result.x[0],
                'spacing': best_result.x[1],
                'velocity': best_result.x[2],
                'max_temperature': best_result.fun,
                'heat_transfer_coefficient': analysis.heat_transfer_coefficient,
                'pressure_drop': analysis.pressure_drop,
                'pumping_power': analysis.pumping_power,
                'coolant_temp_rise': analysis.coolant_temperature_rise,
                'reynolds_number': analysis.reynolds_number,
                'success': True
            }
            
            print(f"  ✓ Optimal design:")
            print(f"    D = {best_result.x[0]*1000:.2f} mm, P = {best_result.x[1]*1000:.2f} mm, V = {best_result.x[2]:.2f} m/s")
            print(f"    T_max = {best_result.fun:.1f}°C, h = {analysis.heat_transfer_coefficient/1000:.2f} kW/m²·K")
        else:
            print(f"  ✗ Optimization failed")
            if optimization_errors:
                print(f"    Errors: {optimization_errors[0] if len(optimization_errors) > 0 else 'Unknown'}")
            # Try to find a feasible point with relaxed constraints
            print(f"    Attempting to find feasible design with relaxed constraints...")
            # Try with higher limits
            try:
                relaxed_result, relaxed_channel, relaxed_analysis = find_feasible_design(
                    material, heat_flux, coolant_temp, coolant, channel_length,
                    max_pressure_drop*2, max_pumping_power*2, max_dT_coolant*1.5
                )
                if relaxed_result:
                    results[mat_name] = {
                        'diameter': relaxed_result['diameter'],
                        'spacing': relaxed_result['spacing'],
                        'velocity': relaxed_result['velocity'],
                        'max_temperature': relaxed_result['max_temperature'],
                        'heat_transfer_coefficient': relaxed_analysis.heat_transfer_coefficient,
                        'pressure_drop': relaxed_analysis.pressure_drop,
                        'pumping_power': relaxed_analysis.pumping_power,
                        'coolant_temp_rise': relaxed_analysis.coolant_temperature_rise,
                        'reynolds_number': relaxed_analysis.reynolds_number,
                        'success': True,
                        'relaxed_constraints': True
                    }
                    print(f"  ✓ Found feasible design with relaxed constraints")
                else:
                    results[mat_name] = {'success': False}
            except:
                results[mat_name] = {'success': False}
    
    return results

def uq_comparison(materials, heat_flux_mean=10e6, h_mean=11000.0):
    """
    Compare uncertainty quantification results across materials.
    
    Returns:
        Dictionary with UQ results for each material
    """
    print("\n" + "="*80)
    print("UNCERTAINTY QUANTIFICATION COMPARISON")
    print("="*80)
    
    results = {}
    
    for mat_name, material in materials.items():
        print(f"\nAnalyzing {MATERIAL_LABELS.get(mat_name, mat_name)}...")
        
        try:
            uq = UncertaintyQuantification(
                material_file=None,  # Will use material directly
                material_name=mat_name,
                use_temp_dependent=True
            )
            
            # Set material manually (workaround for UQ interface)
            uq.analyzer = ThermalAnalysis(material=material, h=h_mean, thickness=0.01, use_temp_dependent=True)
            
            # Set uncertainty distributions
            uq.set_default_uncertainties(
                heat_flux_mean=heat_flux_mean,
                heat_flux_std_pct=7.5,
                h_mean=h_mean,
                h_std_pct=15.0
            )
            
            # Run Monte Carlo simulation
            print("  Running Monte Carlo simulation (n=500)...")
            mc_results = uq.monte_carlo_simulation(n_samples=500)
            
            # Compute statistics
            stats = uq.compute_statistics()
            
            # Extract max_temperature statistics (nested dictionary structure)
            if 'max_temperature' in stats:
                temp_stats = stats['max_temperature']
                results[mat_name] = {
                    'mean_temp': temp_stats['mean'],
                    'std_temp': temp_stats['std'],
                    'min_temp': temp_stats['min'],
                    'max_temp': temp_stats['max'],
                    'p95_temp': temp_stats['q95'],
                    'p05_temp': temp_stats['q5'],
                    'mc_results': mc_results
                }
                
                print(f"  ✓ Mean T_max: {temp_stats['mean']:.1f}°C")
                print(f"  ✓ Std dev: {temp_stats['std']:.1f}°C")
                print(f"  ✓ 95% CI: [{temp_stats['q5']:.1f}, {temp_stats['q95']:.1f}]°C")
            else:
                raise ValueError("max_temperature not found in statistics")
            
        except Exception as e:
            print(f"  ✗ UQ analysis failed: {e}")
            results[mat_name] = None
    
    return results

def integrated_lifetime_analysis(materials, heat_flux=10e6, coolant_temp=300.0, 
                                 neutron_flux=1e18, h=11000.0, max_years=5.0):
    """
    Integrated lifetime analysis combining thermal + damage + cooling effects.
    
    Returns:
        Dictionary with integrated lifetime results
    """
    print("\n" + "="*80)
    print("INTEGRATED LIFETIME ANALYSIS")
    print("="*80)
    
    results = {}
    
    # Get damage models
    damage_models = {}
    damage_models['tungsten'] = NeutronDamageModel.tungsten()
    try:
        damage_models['ferritic_martensitic_steel'] = NeutronDamageModel.steel()
    except:
        damage_models['ferritic_martensitic_steel'] = NeutronDamageModel.tungsten()
    damage_models['sic_sic_composite'] = NeutronDamageModel.tungsten()
    
    for mat_name, material in materials.items():
        print(f"\nAnalyzing {MATERIAL_LABELS.get(mat_name, mat_name)}...")
        
        if mat_name not in damage_models:
            results[mat_name] = None
            continue
        
        analyzer = ThermalAnalysis(material=material, h=h, thickness=0.01, use_temp_dependent=True)
        damage_model = damage_models[mat_name]
        
        # Time points (years)
        time_points = np.linspace(0, max_years, 50)
        time_points_seconds = time_points * 365.25 * 24 * 3600
        
        results[mat_name] = {
            'time_years': [],
            'dpa': [],
            'k_reduction': [],
            'max_temperature': [],
            'temperature_increase': []
        }
        
        # Initial state
        initial_result = analyzer.run_analysis(heat_flux=heat_flux, coolant_temp=coolant_temp)
        initial_temp = initial_result.max_temperature
        initial_back_temp = initial_result.back_surface_temp
        initial_delta_T = initial_result.temperature_drop
        
        for i, t_sec in enumerate(time_points_seconds):
            # Calculate damage
            damage_result = damage_model.calculate_damage(neutron_flux, t_sec)
            
            # Estimate temperature increase due to reduced thermal conductivity
            # When k decreases, the temperature drop across the wall increases
            # T_max = T_back + ΔT, where ΔT = (q * thickness) / k
            # After damage: k_new = k_initial * k_reduction
            # So: ΔT_new = (q * thickness) / k_new = (q * thickness) / (k_initial * k_reduction)
            #     ΔT_new = ΔT_initial / k_reduction
            # Therefore: T_max_new = T_back + ΔT_initial / k_reduction
            # Note: T_back stays the same (cooling unchanged), only ΔT increases
            
            new_delta_T = initial_delta_T / damage_result.thermal_conductivity_reduction
            estimated_temp = initial_back_temp + new_delta_T
            
            results[mat_name]['time_years'].append(time_points[i])
            results[mat_name]['dpa'].append(damage_result.dpa)
            results[mat_name]['k_reduction'].append(damage_result.thermal_conductivity_reduction)
            results[mat_name]['max_temperature'].append(estimated_temp)
            results[mat_name]['temperature_increase'].append(estimated_temp - initial_temp)
        
        print(f"  ✓ Initial T_max: {initial_temp:.1f}°C")
        print(f"  ✓ After {max_years} years: T_max = {results[mat_name]['max_temperature'][-1]:.1f}°C")
        print(f"  ✓ Temperature increase: {results[mat_name]['temperature_increase'][-1]:.1f}°C")
    
    return results

def create_comprehensive_visualizations(all_results, results_dir):
    """
    Create all comprehensive visualization figures.
    
    Args:
        all_results: Dictionary containing all analysis results
        results_dir: Directory to save figures
    """
    print("\n" + "="*80)
    print("CREATING COMPREHENSIVE VISUALIZATIONS")
    print("="*80)
    
    # Figure 1: Material Comparison Matrix
    create_material_comparison_matrix(all_results, results_dir)
    
    # Figure 2: Steady-State Thermal Performance
    create_steady_state_plots(all_results, results_dir)
    
    # Figure 3: Transient Behavior Comparison
    create_transient_plots(all_results, results_dir)
    
    # Figure 4: Neutron Damage Evolution
    create_damage_plots(all_results, results_dir)
    
    # Figure 5: Cooling Optimization Comparison
    create_cooling_plots(all_results, results_dir)
    
    # Figure 6: Uncertainty Quantification Comparison
    create_uq_plots(all_results, results_dir)
    
    # Figure 7: Integrated Lifetime Predictions
    create_lifetime_plots(all_results, results_dir)
    
    # Figure 8: Comprehensive Summary Dashboard
    create_summary_dashboard(all_results, results_dir)

def create_material_comparison_matrix(all_results, results_dir):
    """Create material comparison matrix figure."""
    print("  Creating material comparison matrix...")
    
    fig = plt.figure(figsize=(20, 16))
    gs = fig.add_gridspec(3, 4, hspace=0.3, wspace=0.3)
    
    materials = list(all_results['steady_state'].keys())
    
    # Plot 1: Max Temperature vs Heat Flux
    ax1 = fig.add_subplot(gs[0, 0])
    for mat_name in materials:
        if mat_name in all_results['steady_state']:
            data = all_results['steady_state'][mat_name]
            ax1.plot(np.array(data['heat_fluxes'])/1e6, data['max_temperatures'],
                   color=MATERIAL_COLORS.get(mat_name, 'black'),
                   linewidth=2.5, marker='o', markersize=6,
                   label=MATERIAL_LABELS.get(mat_name, mat_name))
            # Add material limit line
            limit = MATERIAL_TEMP_LIMITS.get(mat_name, 3000.0)
            ax1.axhline(y=limit, color=MATERIAL_COLORS.get(mat_name, 'black'),
                       linestyle='--', alpha=0.5, linewidth=1.5)
    ax1.set_xlabel('Heat Flux (MW/m²)', fontweight='bold')
    ax1.set_ylabel('Maximum Temperature (°C)', fontweight='bold')
    ax1.set_title('Steady-State Thermal Performance', fontweight='bold', fontsize=12)
    ax1.grid(True, alpha=0.3, linestyle=':')
    ax1.legend(loc='best', framealpha=0.9)
    
    # Plot 2: Neutron Damage Lifetime
    ax2 = fig.add_subplot(gs[0, 1])
    if 'damage' in all_results:
        lifetimes = []
        labels = []
        colors_list = []
        for mat_name in materials:
            if mat_name in all_results['damage'] and all_results['damage'][mat_name]:
                lifetimes.append(all_results['damage'][mat_name]['lifetime_years'])
                labels.append(MATERIAL_LABELS.get(mat_name, mat_name))
                colors_list.append(MATERIAL_COLORS.get(mat_name, 'gray'))
        
        if lifetimes:
            bars = ax2.bar(range(len(lifetimes)), lifetimes, color=colors_list, alpha=0.7, edgecolor='black', linewidth=1.5)
            ax2.set_xticks(range(len(labels)))
            ax2.set_xticklabels(labels, rotation=45, ha='right')
            ax2.set_ylabel('Material Lifetime (years)', fontweight='bold')
            ax2.set_title('Neutron Damage Lifetime\n@ 1×10¹⁸ n/m²·s', fontweight='bold', fontsize=12)
            ax2.grid(True, alpha=0.3, linestyle=':', axis='y')
            # Add value labels on bars
            for i, (bar, val) in enumerate(zip(bars, lifetimes)):
                ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1,
                        f'{val:.2f}', ha='center', va='bottom', fontweight='bold')
    
    # Plot 3: Optimal Cooling Requirements
    ax3 = fig.add_subplot(gs[0, 2])
    if 'cooling' in all_results:
        h_values = []
        labels = []
        colors_list = []
        for mat_name in materials:
            if mat_name in all_results['cooling'] and all_results['cooling'][mat_name].get('success'):
                h_values.append(all_results['cooling'][mat_name]['heat_transfer_coefficient']/1000)
                labels.append(MATERIAL_LABELS.get(mat_name, mat_name))
                colors_list.append(MATERIAL_COLORS.get(mat_name, 'gray'))
        
        if h_values:
            bars = ax3.bar(range(len(h_values)), h_values, color=colors_list, alpha=0.7, edgecolor='black', linewidth=1.5)
            ax3.set_xticks(range(len(labels)))
            ax3.set_xticklabels(labels, rotation=45, ha='right')
            ax3.set_ylabel('Optimal h (kW/m²·K)', fontweight='bold')
            ax3.set_title('Optimal Cooling Requirements', fontweight='bold', fontsize=12)
            ax3.grid(True, alpha=0.3, linestyle=':', axis='y')
            ax3.axhline(y=11.0, color='orange', linestyle='--', linewidth=2, label='Typical (11 kW/m²·K)')
            for i, (bar, val) in enumerate(zip(bars, h_values)):
                ax3.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.2,
                        f'{val:.1f}', ha='center', va='bottom', fontweight='bold')
            ax3.legend(loc='upper left')
    
    # Plot 4: Temperature Uncertainty (UQ)
    ax4 = fig.add_subplot(gs[0, 3])
    if 'uq' in all_results:
        means = []
        stds = []
        labels = []
        colors_list = []
        for mat_name in materials:
            if mat_name in all_results['uq'] and all_results['uq'][mat_name]:
                means.append(all_results['uq'][mat_name]['mean_temp'])
                stds.append(all_results['uq'][mat_name]['std_temp'])
                labels.append(MATERIAL_LABELS.get(mat_name, mat_name))
                colors_list.append(MATERIAL_COLORS.get(mat_name, 'gray'))
        
        if means:
            x_pos = np.arange(len(means))
            bars = ax4.bar(x_pos, means, yerr=stds, color=colors_list, alpha=0.7,
                          edgecolor='black', linewidth=1.5, capsize=5)
            ax4.set_xticks(x_pos)
            ax4.set_xticklabels(labels, rotation=45, ha='right')
            ax4.set_ylabel('Mean T_max ± σ (°C)', fontweight='bold')
            ax4.set_title('Uncertainty in Max Temperature', fontweight='bold', fontsize=12)
            ax4.grid(True, alpha=0.3, linestyle=':', axis='y')
    
    # Row 2: Detailed comparisons
    # Plot 5: Temperature Drop Comparison
    ax5 = fig.add_subplot(gs[1, 0])
    for mat_name in materials:
        if mat_name in all_results['steady_state']:
            data = all_results['steady_state'][mat_name]
            ax5.plot(np.array(data['heat_fluxes'])/1e6, data['temperature_drops'],
                   color=MATERIAL_COLORS.get(mat_name, 'black'),
                   linewidth=2.5, marker='s', markersize=6,
                   label=MATERIAL_LABELS.get(mat_name, mat_name))
    ax5.set_xlabel('Heat Flux (MW/m²)', fontweight='bold')
    ax5.set_ylabel('Temperature Drop (°C)', fontweight='bold')
    ax5.set_title('Temperature Drop Across Wall', fontweight='bold', fontsize=12)
    ax5.grid(True, alpha=0.3, linestyle=':')
    ax5.legend(loc='best', framealpha=0.9)
    
    # Plot 6: DPA Accumulation
    ax6 = fig.add_subplot(gs[1, 1])
    if 'damage' in all_results:
        for mat_name in materials:
            if mat_name in all_results['damage'] and all_results['damage'][mat_name]:
                data = all_results['damage'][mat_name]
                ax6.plot(data['exposure_times'], data['dpa_values'],
                       color=MATERIAL_COLORS.get(mat_name, 'black'),
                       linewidth=2.5, marker='^', markersize=6,
                       label=MATERIAL_LABELS.get(mat_name, mat_name))
    ax6.set_xlabel('Exposure Time (years)', fontweight='bold')
    ax6.set_ylabel('Displacement per Atom (DPA)', fontweight='bold')
    ax6.set_title('Neutron Damage Accumulation', fontweight='bold', fontsize=12)
    ax6.grid(True, alpha=0.3, linestyle=':')
    ax6.legend(loc='best', framealpha=0.9)
    
    # Plot 7: Thermal Conductivity Degradation
    ax7 = fig.add_subplot(gs[1, 2])
    if 'damage' in all_results:
        for mat_name in materials:
            if mat_name in all_results['damage'] and all_results['damage'][mat_name]:
                data = all_results['damage'][mat_name]
                ax7.plot(data['exposure_times'], data['k_reductions'],
                       color=MATERIAL_COLORS.get(mat_name, 'black'),
                       linewidth=2.5, marker='d', markersize=6,
                       label=MATERIAL_LABELS.get(mat_name, mat_name))
        ax7.axhline(y=0.5, color='red', linestyle='--', linewidth=2, alpha=0.7, label='50% limit')
    ax7.set_xlabel('Exposure Time (years)', fontweight='bold')
    ax7.set_ylabel('Thermal Conductivity Factor (k/k₀)', fontweight='bold')
    ax7.set_title('Thermal Conductivity Degradation', fontweight='bold', fontsize=12)
    ax7.grid(True, alpha=0.3, linestyle=':')
    ax7.legend(loc='best', framealpha=0.9)
    ax7.set_ylim([0.4, 1.05])
    
    # Plot 8: Cooling Channel Parameters
    ax8 = fig.add_subplot(gs[1, 3])
    if 'cooling' in all_results:
        diameters = []
        velocities = []
        labels = []
        colors_list = []
        for mat_name in materials:
            if mat_name in all_results['cooling'] and all_results['cooling'][mat_name].get('success'):
                diameters.append(all_results['cooling'][mat_name]['diameter']*1000)
                velocities.append(all_results['cooling'][mat_name]['velocity'])
                labels.append(MATERIAL_LABELS.get(mat_name, mat_name))
                colors_list.append(MATERIAL_COLORS.get(mat_name, 'gray'))
        
        if diameters:
            scatter = ax8.scatter(diameters, velocities, c=colors_list, s=200, alpha=0.7,
                                 edgecolors='black', linewidth=1.5)
            for i, label in enumerate(labels):
                ax8.annotate(label, (diameters[i], velocities[i]),
                           xytext=(5, 5), textcoords='offset points', fontsize=9)
            ax8.set_xlabel('Channel Diameter (mm)', fontweight='bold')
            ax8.set_ylabel('Flow Velocity (m/s)', fontweight='bold')
            ax8.set_title('Optimal Cooling Channel Design', fontweight='bold', fontsize=12)
            ax8.grid(True, alpha=0.3, linestyle=':')
    
    # Row 3: Summary statistics
    # Plot 9-12: Summary tables and key metrics
    # Create summary table
    ax9 = fig.add_subplot(gs[2, :])
    ax9.axis('off')
    
    # Create summary table data
    table_data = [['Material', 'T_max @ 10 MW/m² (°C)', 'Lifetime (years)', 'Optimal h (kW/m²·K)', 'UQ Mean ± σ (°C)']]
    
    for mat_name in materials:
        row = [MATERIAL_LABELS.get(mat_name, mat_name)]
        
        # T_max
        if mat_name in all_results['steady_state']:
            data = all_results['steady_state'][mat_name]
            q_10mw_idx = None
            for i, q in enumerate(data['heat_fluxes']):
                if abs(q - 10e6) < 1e5:
                    q_10mw_idx = i
                    break
            if q_10mw_idx is not None:
                row.append(f"{data['max_temperatures'][q_10mw_idx]:.1f}")
            else:
                row.append("N/A")
        else:
            row.append("N/A")
        
        # Lifetime
        if mat_name in all_results.get('damage', {}) and all_results['damage'].get(mat_name):
            row.append(f"{all_results['damage'][mat_name]['lifetime_years']:.2f}")
        else:
            row.append("N/A")
        
        # Optimal h
        if mat_name in all_results.get('cooling', {}) and all_results['cooling'].get(mat_name, {}).get('success'):
            row.append(f"{all_results['cooling'][mat_name]['heat_transfer_coefficient']/1000:.2f}")
        else:
            row.append("N/A")
        
        # UQ
        if mat_name in all_results.get('uq', {}) and all_results['uq'].get(mat_name):
            row.append(f"{all_results['uq'][mat_name]['mean_temp']:.1f} ± {all_results['uq'][mat_name]['std_temp']:.1f}")
        else:
            row.append("N/A")
        
        table_data.append(row)
    
    table = ax9.table(cellText=table_data[1:], colLabels=table_data[0],
                     cellLoc='center', loc='center',
                     colWidths=[0.25, 0.2, 0.15, 0.2, 0.2])
    table.auto_set_font_size(False)
    table.set_fontsize(10)
    table.scale(1, 2.5)
    
    # Style header
    for i in range(len(table_data[0])):
        table[(0, i)].set_facecolor('#4CAF50')
        table[(0, i)].set_text_props(weight='bold', color='white')
    
    # Style material rows with colors
    for i, mat_name in enumerate(materials, 1):
        color = MATERIAL_COLORS.get(mat_name, 'white')
        for j in range(len(table_data[0])):
            table[(i, j)].set_facecolor(color)
            table[(i, j)].set_alpha(0.3)
    
    ax9.set_title('Material Comparison Summary', fontweight='bold', fontsize=14, pad=20)
    
    plt.suptitle('Comprehensive Material Selection Study: Fusion Reactor First Wall\n'
                'Material Comparison Matrix', fontsize=16, fontweight='bold', y=0.995)
    
    output_path = os.path.join(results_dir, 'kabuki_material_comparison_matrix.png')
    plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"    ✓ Saved: {output_path}")

def create_steady_state_plots(all_results, results_dir):
    """Create steady-state thermal performance plots."""
    print("  Creating steady-state thermal performance plots...")
    
    fig, axes = plt.subplots(2, 2, figsize=(16, 12))
    materials = list(all_results['steady_state'].keys())
    
    # Plot 1: Max Temperature vs Heat Flux
    ax1 = axes[0, 0]
    for mat_name in materials:
        if mat_name in all_results['steady_state']:
            data = all_results['steady_state'][mat_name]
            ax1.plot(np.array(data['heat_fluxes'])/1e6, data['max_temperatures'],
                   color=MATERIAL_COLORS.get(mat_name, 'black'),
                   linewidth=3, marker='o', markersize=8,
                   label=MATERIAL_LABELS.get(mat_name, mat_name))
            # Add material limit
            limit = MATERIAL_TEMP_LIMITS.get(mat_name, 3000.0)
            ax1.axhline(y=limit, color=MATERIAL_COLORS.get(mat_name, 'black'),
                       linestyle='--', alpha=0.5, linewidth=2)
    ax1.set_xlabel('Heat Flux (MW/m²)', fontweight='bold')
    ax1.set_ylabel('Maximum Temperature (°C)', fontweight='bold')
    ax1.set_title('Maximum Temperature vs Heat Flux', fontweight='bold', fontsize=13)
    ax1.grid(True, alpha=0.3, linestyle=':')
    ax1.legend(loc='best', framealpha=0.9)
    
    # Plot 2: Temperature Drop
    ax2 = axes[0, 1]
    for mat_name in materials:
        if mat_name in all_results['steady_state']:
            data = all_results['steady_state'][mat_name]
            ax2.plot(np.array(data['heat_fluxes'])/1e6, data['temperature_drops'],
                   color=MATERIAL_COLORS.get(mat_name, 'black'),
                   linewidth=3, marker='s', markersize=8,
                   label=MATERIAL_LABELS.get(mat_name, mat_name))
    ax2.set_xlabel('Heat Flux (MW/m²)', fontweight='bold')
    ax2.set_ylabel('Temperature Drop (°C)', fontweight='bold')
    ax2.set_title('Temperature Drop Across Wall', fontweight='bold', fontsize=13)
    ax2.grid(True, alpha=0.3, linestyle=':')
    ax2.legend(loc='best', framealpha=0.9)
    
    # Plot 3: Back Surface Temperature
    ax3 = axes[1, 0]
    for mat_name in materials:
        if mat_name in all_results['steady_state']:
            data = all_results['steady_state'][mat_name]
            ax3.plot(np.array(data['heat_fluxes'])/1e6, data['back_surface_temps'],
                   color=MATERIAL_COLORS.get(mat_name, 'black'),
                   linewidth=3, marker='^', markersize=8,
                   label=MATERIAL_LABELS.get(mat_name, mat_name))
    ax3.set_xlabel('Heat Flux (MW/m²)', fontweight='bold')
    ax3.set_ylabel('Back Surface Temperature (°C)', fontweight='bold')
    ax3.set_title('Coolant Interface Temperature', fontweight='bold', fontsize=13)
    ax3.grid(True, alpha=0.3, linestyle=':')
    ax3.legend(loc='best', framealpha=0.9)
    
    # Plot 4: Parametric sweep - heat flux vs coolant temp (if available)
    ax4 = axes[1, 1]
    # Create contour plot if we have multiple coolant temps
    # For now, show material comparison at 10 MW/m²
    if 'steady_state' in all_results:
        temps_at_10mw = []
        labels = []
        colors_list = []
        for mat_name in materials:
            if mat_name in all_results['steady_state']:
                data = all_results['steady_state'][mat_name]
                # Find 10 MW/m² point
                for i, q in enumerate(data['heat_fluxes']):
                    if abs(q - 10e6) < 1e5:
                        temps_at_10mw.append(data['max_temperatures'][i])
                        labels.append(MATERIAL_LABELS.get(mat_name, mat_name))
                        colors_list.append(MATERIAL_COLORS.get(mat_name, 'gray'))
                        break
        
        if temps_at_10mw:
            bars = ax4.bar(range(len(temps_at_10mw)), temps_at_10mw, color=colors_list,
                          alpha=0.7, edgecolor='black', linewidth=2)
            ax4.set_xticks(range(len(labels)))
            ax4.set_xticklabels(labels, rotation=45, ha='right')
            ax4.set_ylabel('Maximum Temperature (°C)', fontweight='bold')
            ax4.set_title('Temperature at 10 MW/m² Heat Flux', fontweight='bold', fontsize=13)
            ax4.grid(True, alpha=0.3, linestyle=':', axis='y')
            # Add limit lines
            for i, (mat_name, temp) in enumerate(zip([m for m in materials if m in all_results['steady_state']], temps_at_10mw)):
                limit = MATERIAL_TEMP_LIMITS.get(mat_name, 3000.0)
                ax4.axhline(y=limit, color=MATERIAL_COLORS.get(mat_name, 'black'),
                           linestyle='--', alpha=0.5, linewidth=2)
            # Add value labels
            for bar, val in zip(bars, temps_at_10mw):
                ax4.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 20,
                        f'{val:.0f}°C', ha='center', va='bottom', fontweight='bold')
    
    plt.suptitle('Steady-State Thermal Performance Comparison', fontsize=16, fontweight='bold', y=0.995)
    
    output_path = os.path.join(results_dir, 'kabuki_steady_state_comparison.png')
    plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"    ✓ Saved: {output_path}")

def create_transient_plots(all_results, results_dir):
    """Create transient behavior comparison plots."""
    print("  Creating transient behavior plots...")
    
    if 'transient' not in all_results or not any(all_results['transient'].values()):
        print("    ⚠ No transient data available, skipping...")
        return
    
    fig, axes = plt.subplots(2, 2, figsize=(16, 12))
    materials = [m for m in all_results['transient'].keys() if all_results['transient'][m] is not None]
    
    # Plot 1: Startup temperature evolution
    ax1 = axes[0, 0]
    for mat_name in materials:
        if all_results['transient'][mat_name] and 'startup' in all_results['transient'][mat_name]:
            startup = all_results['transient'][mat_name]['startup']
            ax1.plot(startup.time_points, startup.max_temperature_history,
                   color=MATERIAL_COLORS.get(mat_name, 'black'),
                   linewidth=2.5, label=MATERIAL_LABELS.get(mat_name, mat_name))
    ax1.set_xlabel('Time (s)', fontweight='bold')
    ax1.set_ylabel('Maximum Temperature (°C)', fontweight='bold')
    ax1.set_title('Startup: Temperature Evolution', fontweight='bold', fontsize=13)
    ax1.grid(True, alpha=0.3, linestyle=':')
    ax1.legend(loc='best', framealpha=0.9)
    
    # Plot 2: Shutdown temperature evolution
    ax2 = axes[0, 1]
    for mat_name in materials:
        if all_results['transient'][mat_name] and 'shutdown' in all_results['transient'][mat_name]:
            shutdown = all_results['transient'][mat_name]['shutdown']
            ax2.plot(shutdown.time_points, shutdown.max_temperature_history,
                   color=MATERIAL_COLORS.get(mat_name, 'black'),
                   linewidth=2.5, label=MATERIAL_LABELS.get(mat_name, mat_name))
    ax2.set_xlabel('Time (s)', fontweight='bold')
    ax2.set_ylabel('Maximum Temperature (°C)', fontweight='bold')
    ax2.set_title('Shutdown: Temperature Evolution', fontweight='bold', fontsize=13)
    ax2.grid(True, alpha=0.3, linestyle=':')
    ax2.legend(loc='best', framealpha=0.9)
    
    # Plot 3: Heating/Cooling rates
    ax3 = axes[1, 0]
    for mat_name in materials:
        if all_results['transient'][mat_name] and 'startup' in all_results['transient'][mat_name]:
            startup = all_results['transient'][mat_name]['startup']
            if len(startup.time_points) > 1:
                dt = np.diff(startup.time_points)
                dT = np.diff(startup.max_temperature_history)
                rates = dT / dt
                ax3.plot(startup.time_points[1:], rates,
                       color=MATERIAL_COLORS.get(mat_name, 'black'),
                       linewidth=2.5, label=MATERIAL_LABELS.get(mat_name, mat_name))
    ax3.set_xlabel('Time (s)', fontweight='bold')
    ax3.set_ylabel('Heating Rate (°C/s)', fontweight='bold')
    ax3.set_title('Startup: Heating Rate', fontweight='bold', fontsize=13)
    ax3.grid(True, alpha=0.3, linestyle=':')
    ax3.legend(loc='best', framealpha=0.9)
    
    # Plot 4: Complete cycle comparison
    ax4 = axes[1, 1]
    for mat_name in materials:
        if all_results['transient'][mat_name]:
            if 'startup' in all_results['transient'][mat_name]:
                startup = all_results['transient'][mat_name]['startup']
                ax4.plot(startup.time_points, startup.max_temperature_history,
                       color=MATERIAL_COLORS.get(mat_name, 'black'),
                       linewidth=2.5, linestyle='-', label=f"{MATERIAL_LABELS.get(mat_name, mat_name)} (startup)")
            if 'shutdown' in all_results['transient'][mat_name]:
                shutdown = all_results['transient'][mat_name]['shutdown']
                ax4.plot(shutdown.time_points + (startup.time_points[-1] if 'startup' in all_results['transient'][mat_name] else 0),
                       shutdown.max_temperature_history,
                       color=MATERIAL_COLORS.get(mat_name, 'black'),
                       linewidth=2.5, linestyle='--', label=f"{MATERIAL_LABELS.get(mat_name, mat_name)} (shutdown)")
    ax4.set_xlabel('Time (s)', fontweight='bold')
    ax4.set_ylabel('Maximum Temperature (°C)', fontweight='bold')
    ax4.set_title('Complete Cycle: Startup + Shutdown', fontweight='bold', fontsize=13)
    ax4.grid(True, alpha=0.3, linestyle=':')
    ax4.legend(loc='best', framealpha=0.9)
    
    plt.suptitle('Transient Thermal Behavior Comparison', fontsize=16, fontweight='bold', y=0.995)
    
    output_path = os.path.join(results_dir, 'kabuki_transient_comparison.png')
    plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"    ✓ Saved: {output_path}")

def create_damage_plots(all_results, results_dir):
    """Create neutron damage evolution plots."""
    print("  Creating neutron damage plots...")
    
    if 'damage' not in all_results:
        print("    ⚠ No damage data available, skipping...")
        return
    
    fig, axes = plt.subplots(2, 2, figsize=(16, 12))
    materials = [m for m in all_results['damage'].keys() if all_results['damage'][m] is not None]
    
    # Plot 1: DPA accumulation
    ax1 = axes[0, 0]
    for mat_name in materials:
        data = all_results['damage'][mat_name]
        ax1.plot(data['exposure_times'], data['dpa_values'],
               color=MATERIAL_COLORS.get(mat_name, 'black'),
               linewidth=3, marker='o', markersize=8,
               label=MATERIAL_LABELS.get(mat_name, mat_name))
    ax1.set_xlabel('Exposure Time (years)', fontweight='bold')
    ax1.set_ylabel('Displacement per Atom (DPA)', fontweight='bold')
    ax1.set_title('DPA Accumulation Over Time', fontweight='bold', fontsize=13)
    ax1.grid(True, alpha=0.3, linestyle=':')
    ax1.legend(loc='best', framealpha=0.9)
    
    # Plot 2: Thermal conductivity degradation
    ax2 = axes[0, 1]
    for mat_name in materials:
        data = all_results['damage'][mat_name]
        ax2.plot(data['exposure_times'], data['k_reductions'],
               color=MATERIAL_COLORS.get(mat_name, 'black'),
               linewidth=3, marker='s', markersize=8,
               label=MATERIAL_LABELS.get(mat_name, mat_name))
    ax2.axhline(y=0.5, color='red', linestyle='--', linewidth=2, alpha=0.7, label='50% limit')
    ax2.set_xlabel('Exposure Time (years)', fontweight='bold')
    ax2.set_ylabel('Thermal Conductivity Factor (k/k₀)', fontweight='bold')
    ax2.set_title('Thermal Conductivity Degradation', fontweight='bold', fontsize=13)
    ax2.grid(True, alpha=0.3, linestyle=':')
    ax2.legend(loc='best', framealpha=0.9)
    ax2.set_ylim([0.4, 1.05])
    
    # Plot 3: Swelling
    ax3 = axes[1, 0]
    for mat_name in materials:
        data = all_results['damage'][mat_name]
        ax3.plot(data['exposure_times'], np.array(data['swelling'])*100,
               color=MATERIAL_COLORS.get(mat_name, 'black'),
               linewidth=3, marker='^', markersize=8,
               label=MATERIAL_LABELS.get(mat_name, mat_name))
    ax3.set_xlabel('Exposure Time (years)', fontweight='bold')
    ax3.set_ylabel('Volumetric Swelling (%)', fontweight='bold')
    ax3.set_title('Material Swelling Evolution', fontweight='bold', fontsize=13)
    ax3.grid(True, alpha=0.3, linestyle=':')
    ax3.legend(loc='best', framealpha=0.9)
    
    # Plot 4: Lifetime comparison
    ax4 = axes[1, 1]
    lifetimes = []
    labels = []
    colors_list = []
    for mat_name in materials:
        lifetimes.append(all_results['damage'][mat_name]['lifetime_years'])
        labels.append(MATERIAL_LABELS.get(mat_name, mat_name))
        colors_list.append(MATERIAL_COLORS.get(mat_name, 'gray'))
    
    if lifetimes:
        bars = ax4.bar(range(len(lifetimes)), lifetimes, color=colors_list,
                      alpha=0.7, edgecolor='black', linewidth=2)
        ax4.set_xticks(range(len(labels)))
        ax4.set_xticklabels(labels, rotation=45, ha='right')
        ax4.set_ylabel('Material Lifetime (years)', fontweight='bold')
        ax4.set_title('Neutron Damage Lifetime\n@ 1×10¹⁸ n/m²·s', fontweight='bold', fontsize=13)
        ax4.grid(True, alpha=0.3, linestyle=':', axis='y')
        for bar, val in zip(bars, lifetimes):
            ax4.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1,
                    f'{val:.2f}', ha='center', va='bottom', fontweight='bold')
    
    plt.suptitle('Neutron Damage Evolution Comparison', fontsize=16, fontweight='bold', y=0.995)
    
    output_path = os.path.join(results_dir, 'kabuki_damage_comparison.png')
    plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"    ✓ Saved: {output_path}")

def create_cooling_plots(all_results, results_dir):
    """Create cooling optimization comparison plots."""
    print("  Creating cooling optimization plots...")
    
    if 'cooling' not in all_results:
        print("    ⚠ No cooling data available, skipping...")
        return
    
    fig, axes = plt.subplots(2, 2, figsize=(16, 12))
    materials = [m for m in all_results['cooling'].keys() 
                 if all_results['cooling'][m].get('success', False)]
    
    if not materials:
        print("    ⚠ No successful cooling optimizations, skipping...")
        return
    
    # Plot 1: Optimal temperatures
    ax1 = axes[0, 0]
    temps = [all_results['cooling'][m]['max_temperature'] for m in materials]
    labels = [MATERIAL_LABELS.get(m, m) for m in materials]
    colors_list = [MATERIAL_COLORS.get(m, 'gray') for m in materials]
    bars = ax1.bar(range(len(temps)), temps, color=colors_list, alpha=0.7,
                   edgecolor='black', linewidth=2)
    ax1.set_xticks(range(len(labels)))
    ax1.set_xticklabels(labels, rotation=45, ha='right')
    ax1.set_ylabel('Optimal Max Temperature (°C)', fontweight='bold')
    ax1.set_title('Optimal Cooling: Max Temperature', fontweight='bold', fontsize=13)
    ax1.grid(True, alpha=0.3, linestyle=':', axis='y')
    for bar, val in zip(bars, temps):
        ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 20,
                f'{val:.0f}°C', ha='center', va='bottom', fontweight='bold')
    
    # Plot 2: Heat transfer coefficients
    ax2 = axes[0, 1]
    h_values = [all_results['cooling'][m]['heat_transfer_coefficient']/1000 for m in materials]
    bars = ax2.bar(range(len(h_values)), h_values, color=colors_list, alpha=0.7,
                   edgecolor='black', linewidth=2)
    ax2.set_xticks(range(len(labels)))
    ax2.set_xticklabels(labels, rotation=45, ha='right')
    ax2.set_ylabel('Heat Transfer Coefficient (kW/m²·K)', fontweight='bold')
    ax2.set_title('Optimal Cooling: Heat Transfer Coefficient', fontweight='bold', fontsize=13)
    ax2.grid(True, alpha=0.3, linestyle=':', axis='y')
    ax2.axhline(y=11.0, color='orange', linestyle='--', linewidth=2, label='Typical (11 kW/m²·K)')
    for bar, val in zip(bars, h_values):
        ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.2,
                f'{val:.1f}', ha='center', va='bottom', fontweight='bold')
    ax2.legend(loc='upper left')
    
    # Plot 3: Channel parameters scatter
    ax3 = axes[1, 0]
    diameters = [all_results['cooling'][m]['diameter']*1000 for m in materials]
    velocities = [all_results['cooling'][m]['velocity'] for m in materials]
    scatter = ax3.scatter(diameters, velocities, c=colors_list, s=300, alpha=0.7,
                         edgecolors='black', linewidth=2)
    for i, label in enumerate(labels):
        ax3.annotate(label, (diameters[i], velocities[i]),
                    xytext=(5, 5), textcoords='offset points', fontsize=10, fontweight='bold')
    ax3.set_xlabel('Channel Diameter (mm)', fontweight='bold')
    ax3.set_ylabel('Flow Velocity (m/s)', fontweight='bold')
    ax3.set_title('Optimal Channel Design Parameters', fontweight='bold', fontsize=13)
    ax3.grid(True, alpha=0.3, linestyle=':')
    
    # Plot 4: Pressure drop and pumping power
    ax4 = axes[1, 1]
    pressure_drops = [all_results['cooling'][m]['pressure_drop']/1e6 for m in materials]
    pumping_powers = [all_results['cooling'][m]['pumping_power']/1e3 for m in materials]
    
    ax4_twin = ax4.twinx()
    bars1 = ax4.bar(np.arange(len(materials)) - 0.2, pressure_drops, 0.4,
                   color=colors_list, alpha=0.7, edgecolor='black', linewidth=1.5,
                   label='Pressure Drop')
    bars2 = ax4_twin.bar(np.arange(len(materials)) + 0.2, pumping_powers, 0.4,
                        color=colors_list, alpha=0.5, edgecolor='black', linewidth=1.5,
                        label='Pumping Power')
    
    ax4.set_xticks(range(len(labels)))
    ax4.set_xticklabels(labels, rotation=45, ha='right')
    ax4.set_ylabel('Pressure Drop (MPa)', fontweight='bold')
    ax4_twin.set_ylabel('Pumping Power (kW)', fontweight='bold')
    ax4.set_title('Optimal Cooling: Pressure Drop & Pumping Power', fontweight='bold', fontsize=13)
    ax4.grid(True, alpha=0.3, linestyle=':', axis='y')
    
    # Combine legends
    lines1, labels1 = ax4.get_legend_handles_labels()
    lines2, labels2 = ax4_twin.get_legend_handles_labels()
    ax4.legend(lines1 + lines2, labels1 + labels2, loc='upper left')
    
    plt.suptitle('Cooling Channel Optimization Comparison', fontsize=16, fontweight='bold', y=0.995)
    
    output_path = os.path.join(results_dir, 'kabuki_cooling_comparison.png')
    plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"    ✓ Saved: {output_path}")

def create_uq_plots(all_results, results_dir):
    """Create uncertainty quantification comparison plots."""
    print("  Creating UQ comparison plots...")
    
    if 'uq' not in all_results:
        print("    ⚠ No UQ data available, skipping...")
        return
    
    materials = [m for m in all_results['uq'].keys() if all_results['uq'][m] is not None]
    
    if not materials:
        print("    ⚠ No UQ results available, skipping...")
        return
    
    fig, axes = plt.subplots(2, 2, figsize=(16, 12))
    
    # Plot 1: Mean and standard deviation
    ax1 = axes[0, 0]
    means = [all_results['uq'][m]['mean_temp'] for m in materials]
    stds = [all_results['uq'][m]['std_temp'] for m in materials]
    labels = [MATERIAL_LABELS.get(m, m) for m in materials]
    colors_list = [MATERIAL_COLORS.get(m, 'gray') for m in materials]
    
    x_pos = np.arange(len(means))
    bars = ax1.bar(x_pos, means, yerr=stds, color=colors_list, alpha=0.7,
                  edgecolor='black', linewidth=2, capsize=5)
    ax1.set_xticks(x_pos)
    ax1.set_xticklabels(labels, rotation=45, ha='right')
    ax1.set_ylabel('Mean T_max ± σ (°C)', fontweight='bold')
    ax1.set_title('Uncertainty in Maximum Temperature', fontweight='bold', fontsize=13)
    ax1.grid(True, alpha=0.3, linestyle=':', axis='y')
    
    # Plot 2: Confidence intervals
    ax2 = axes[0, 1]
    p05 = [all_results['uq'][m]['p05_temp'] for m in materials]
    p95 = [all_results['uq'][m]['p95_temp'] for m in materials]
    means = [all_results['uq'][m]['mean_temp'] for m in materials]
    
    for i, (m, p5, p95_val, mean) in enumerate(zip(materials, p05, p95, means)):
        ax2.barh(i, p95_val - p5, left=p5, color=colors_list[i], alpha=0.5, edgecolor='black')
        ax2.plot([mean], [i], 'o', color='black', markersize=10)
    
    ax2.set_yticks(range(len(labels)))
    ax2.set_yticklabels(labels)
    ax2.set_xlabel('Temperature (°C)', fontweight='bold')
    ax2.set_title('95% Confidence Intervals', fontweight='bold', fontsize=13)
    ax2.grid(True, alpha=0.3, linestyle=':', axis='x')
    
    # Plot 3: Distribution comparison (if MC results available)
    ax3 = axes[1, 0]
    for i, mat_name in enumerate(materials):
        if 'mc_results' in all_results['uq'][mat_name]:
            mc_data = all_results['uq'][mat_name]['mc_results']
            if 'max_temperature' in mc_data.columns:
                ax3.hist(mc_data['max_temperature'], bins=30, alpha=0.5,
                        color=MATERIAL_COLORS.get(mat_name, 'gray'),
                        label=MATERIAL_LABELS.get(mat_name, mat_name),
                        edgecolor='black', linewidth=1)
    ax3.set_xlabel('Maximum Temperature (°C)', fontweight='bold')
    ax3.set_ylabel('Frequency', fontweight='bold')
    ax3.set_title('Temperature Distribution Comparison', fontweight='bold', fontsize=13)
    ax3.grid(True, alpha=0.3, linestyle=':', axis='y')
    ax3.legend(loc='best', framealpha=0.9)
    
    # Plot 4: Coefficient of variation
    ax4 = axes[1, 1]
    cv_values = [all_results['uq'][m]['std_temp'] / all_results['uq'][m]['mean_temp'] * 100 
                 for m in materials]
    bars = ax4.bar(range(len(cv_values)), cv_values, color=colors_list, alpha=0.7,
                   edgecolor='black', linewidth=2)
    ax4.set_xticks(range(len(labels)))
    ax4.set_xticklabels(labels, rotation=45, ha='right')
    ax4.set_ylabel('Coefficient of Variation (%)', fontweight='bold')
    ax4.set_title('Uncertainty Relative to Mean', fontweight='bold', fontsize=13)
    ax4.grid(True, alpha=0.3, linestyle=':', axis='y')
    for bar, val in zip(bars, cv_values):
        ax4.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1,
                f'{val:.1f}%', ha='center', va='bottom', fontweight='bold')
    
    plt.suptitle('Uncertainty Quantification Comparison', fontsize=16, fontweight='bold', y=0.995)
    
    output_path = os.path.join(results_dir, 'kabuki_uq_comparison.png')
    plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"    ✓ Saved: {output_path}")

def create_lifetime_plots(all_results, results_dir):
    """Create integrated lifetime prediction plots."""
    print("  Creating integrated lifetime plots...")
    
    if 'lifetime' not in all_results:
        print("    ⚠ No lifetime data available, skipping...")
        return
    
    materials = [m for m in all_results['lifetime'].keys() if all_results['lifetime'][m] is not None]
    
    if not materials:
        print("    ⚠ No lifetime results available, skipping...")
        return
    
    fig, axes = plt.subplots(2, 2, figsize=(16, 12))
    
    # Plot 1: Temperature evolution over time
    ax1 = axes[0, 0]
    for mat_name in materials:
        data = all_results['lifetime'][mat_name]
        ax1.plot(data['time_years'], data['max_temperature'],
               color=MATERIAL_COLORS.get(mat_name, 'black'),
               linewidth=3, marker='o', markersize=6,
               label=MATERIAL_LABELS.get(mat_name, mat_name))
        # Add material limit
        limit = MATERIAL_TEMP_LIMITS.get(mat_name, 3000.0)
        ax1.axhline(y=limit, color=MATERIAL_COLORS.get(mat_name, 'black'),
                   linestyle='--', alpha=0.5, linewidth=2)
    ax1.set_xlabel('Exposure Time (years)', fontweight='bold')
    ax1.set_ylabel('Maximum Temperature (°C)', fontweight='bold')
    ax1.set_title('Temperature Evolution with Neutron Damage', fontweight='bold', fontsize=13)
    ax1.grid(True, alpha=0.3, linestyle=':')
    ax1.legend(loc='best', framealpha=0.9)
    
    # Plot 2: Temperature increase
    ax2 = axes[0, 1]
    for mat_name in materials:
        data = all_results['lifetime'][mat_name]
        ax2.plot(data['time_years'], data['temperature_increase'],
               color=MATERIAL_COLORS.get(mat_name, 'black'),
               linewidth=3, marker='s', markersize=6,
               label=MATERIAL_LABELS.get(mat_name, mat_name))
    ax2.set_xlabel('Exposure Time (years)', fontweight='bold')
    ax2.set_ylabel('Temperature Increase (°C)', fontweight='bold')
    ax2.set_title('Temperature Increase Due to Damage', fontweight='bold', fontsize=13)
    ax2.grid(True, alpha=0.3, linestyle=':')
    ax2.legend(loc='best', framealpha=0.9)
    
    # Plot 3: Combined DPA and temperature
    ax3 = axes[1, 0]
    for mat_name in materials:
        data = all_results['lifetime'][mat_name]
        ax3_twin = ax3.twinx()
        line1 = ax3.plot(data['time_years'], data['max_temperature'],
                       color=MATERIAL_COLORS.get(mat_name, 'black'),
                       linewidth=3, marker='o', markersize=6,
                       label=f"{MATERIAL_LABELS.get(mat_name, mat_name)} (T)")
        line2 = ax3_twin.plot(data['time_years'], data['dpa'],
                            color=MATERIAL_COLORS.get(mat_name, 'black'),
                            linewidth=2, linestyle='--', marker='s', markersize=4,
                            label=f"{MATERIAL_LABELS.get(mat_name, mat_name)} (DPA)")
    ax3.set_xlabel('Exposure Time (years)', fontweight='bold')
    ax3.set_ylabel('Maximum Temperature (°C)', fontweight='bold', color='black')
    ax3_twin.set_ylabel('Displacement per Atom (DPA)', fontweight='bold', color='gray')
    ax3.set_title('Combined Temperature and Damage Evolution', fontweight='bold', fontsize=13)
    ax3.grid(True, alpha=0.3, linestyle=':')
    # Combine legends
    lines1, labels1 = ax3.get_legend_handles_labels()
    lines2, labels2 = ax3_twin.get_legend_handles_labels()
    ax3.legend(lines1 + lines2, labels1 + labels2, loc='best', framealpha=0.9)
    
    # Plot 4: Thermal conductivity degradation
    ax4 = axes[1, 1]
    for mat_name in materials:
        data = all_results['lifetime'][mat_name]
        ax4.plot(data['time_years'], data['k_reduction'],
               color=MATERIAL_COLORS.get(mat_name, 'black'),
               linewidth=3, marker='d', markersize=6,
               label=MATERIAL_LABELS.get(mat_name, mat_name))
    ax4.axhline(y=0.5, color='red', linestyle='--', linewidth=2, alpha=0.7, label='50% limit')
    ax4.set_xlabel('Exposure Time (years)', fontweight='bold')
    ax4.set_ylabel('Thermal Conductivity Factor (k/k₀)', fontweight='bold')
    ax4.set_title('Thermal Conductivity Degradation Over Time', fontweight='bold', fontsize=13)
    ax4.grid(True, alpha=0.3, linestyle=':')
    ax4.legend(loc='best', framealpha=0.9)
    ax4.set_ylim([0.4, 1.05])
    
    plt.suptitle('Integrated Lifetime Predictions', fontsize=16, fontweight='bold', y=0.995)
    
    output_path = os.path.join(results_dir, 'kabuki_lifetime_predictions.png')
    plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"    ✓ Saved: {output_path}")

def create_summary_dashboard(all_results, results_dir):
    """Create comprehensive summary dashboard."""
    print("  Creating summary dashboard...")
    
    fig = plt.figure(figsize=(24, 18))
    gs = fig.add_gridspec(4, 4, hspace=0.35, wspace=0.3)
    
    materials = list(all_results.get('steady_state', {}).keys())
    
    # Create multiple summary panels
    # (This would be a comprehensive dashboard with key metrics)
    # For brevity, creating a key metrics summary
    
    ax = fig.add_subplot(gs[:, :])
    ax.axis('off')
    
    # Create comprehensive summary table
    summary_data = []
    summary_data.append(['Material', 'T_max @ 10 MW/m²', 'Lifetime (years)', 
                        'Optimal h (kW/m²·K)', 'UQ Mean ± σ', 'Damage k/k0 @ 1yr'])
    
    for mat_name in materials:
        row = [MATERIAL_LABELS.get(mat_name, mat_name)]
        
        # T_max at 10 MW/m²
        if mat_name in all_results.get('steady_state', {}):
            data = all_results['steady_state'][mat_name]
            for i, q in enumerate(data['heat_fluxes']):
                if abs(q - 10e6) < 1e5:
                    row.append(f"{data['max_temperatures'][i]:.1f}°C")
                    break
            else:
                row.append("N/A")
        else:
            row.append("N/A")
        
        # Lifetime
        if mat_name in all_results.get('damage', {}) and all_results['damage'].get(mat_name):
            row.append(f"{all_results['damage'][mat_name]['lifetime_years']:.2f}")
        else:
            row.append("N/A")
        
        # Optimal h
        if mat_name in all_results.get('cooling', {}) and all_results['cooling'].get(mat_name, {}).get('success'):
            row.append(f"{all_results['cooling'][mat_name]['heat_transfer_coefficient']/1000:.2f}")
        else:
            row.append("N/A")
        
        # UQ
        if mat_name in all_results.get('uq', {}) and all_results['uq'].get(mat_name):
            row.append(f"{all_results['uq'][mat_name]['mean_temp']:.1f} ± {all_results['uq'][mat_name]['std_temp']:.1f}")
        else:
            row.append("N/A")
        
        # Damage k/k0 at 1 year
        if mat_name in all_results.get('damage', {}) and all_results['damage'].get(mat_name):
            if len(all_results['damage'][mat_name]['exposure_times']) > 1:
                row.append(f"{all_results['damage'][mat_name]['k_reductions'][1]:.3f}")
            else:
                row.append("N/A")
        else:
            row.append("N/A")
        
        summary_data.append(row)
    
    table = ax.table(cellText=summary_data[1:], colLabels=summary_data[0],
                    cellLoc='center', loc='center',
                    colWidths=[0.2, 0.15, 0.12, 0.15, 0.18, 0.15])
    table.auto_set_font_size(False)
    table.set_fontsize(11)
    table.scale(1, 3)
    
    # Style header
    for i in range(len(summary_data[0])):
        table[(0, i)].set_facecolor('#2E86AB')
        table[(0, i)].set_text_props(weight='bold', color='white', size=12)
    
    # Style material rows
    for i, mat_name in enumerate(materials, 1):
        color = MATERIAL_COLORS.get(mat_name, 'white')
        for j in range(len(summary_data[0])):
            table[(i, j)].set_facecolor(color)
            table[(i, j)].set_alpha(0.2)
            table[(i, j)].set_text_props(size=11)
    
    ax.set_title('Comprehensive Material Selection Summary Dashboard\n'
                'Fusion Reactor First Wall: All Analysis Results', 
                fontweight='bold', fontsize=16, pad=30)
    
    output_path = os.path.join(results_dir, 'kabuki_summary_dashboard.png')
    plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"    ✓ Saved: {output_path}")

if __name__ == "__main__":
    print("="*80)
    print(" " * 20 + "KABUKI TEST CASE")
    print(" " * 15 + "Comprehensive Material Selection Study")
    print(" " * 10 + "Fusion Reactor First Wall Analysis")
    print("="*80)
    
    # Initialize
    library = MaterialLibrary()
    results_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'results')
    os.makedirs(results_dir, exist_ok=True)
    
    # Load materials
    print("\nLoading materials...")
    materials = load_materials(library)
    
    if not materials:
        print("ERROR: No materials loaded. Exiting.")
        sys.exit(1)
    
    print(f"\n✓ Loaded {len(materials)} materials for comparison")
    
    # Parametric ranges
    # Note: Full range for tungsten, but steel and SiC will be limited by their capabilities
    # Add lower heat fluxes for materials with lower thermal conductivity
    heat_fluxes = np.array([0.5e6, 1.0e6, 1.5e6, 2.0e6, 2.5e6, 3.0e6,  # For steel/SiC
                            5e6, 6e6, 7e6, 8e6, 9e6, 10e6, 11e6, 12e6, 13e6, 14e6, 15e6])  # For tungsten
    coolant_temp = 300.0  # °C
    h_default = 11000.0  # W/m²·K (11 kW/m²·K)
    neutron_flux = 1e18  # n/m²·s
    
    # Material-specific heat flux limits are handled in steady_state_thermal_comparison function
    
    # Run all analyses
    all_results = {}
    
    # 1. Steady-state thermal analysis
    all_results['steady_state'] = steady_state_thermal_comparison(
        materials, heat_fluxes, coolant_temp, h_default
    )
    
    # 2. Transient analysis (use material-appropriate heat flux)
    # For materials that can't handle 10 MW/m², use their max capability
    transient_heat_fluxes = {}
    for mat_name in materials.keys():
        max_q = MATERIAL_MAX_HEAT_FLUX.get(mat_name, 10.0) * 1e6
        # Use 80% of max to stay within safe operating range
        transient_heat_fluxes[mat_name] = min(10e6, max_q * 0.8)
    
    all_results['transient'] = transient_analysis_comparison(
        materials, heat_flux=10e6, coolant_temp=coolant_temp, h=h_default
    )
    
    # 3. Neutron damage analysis
    all_results['damage'] = neutron_damage_comparison(
        materials, neutron_flux=neutron_flux
    )
    
    # 4. Cooling optimization (use material-appropriate heat flux)
    all_results['cooling'] = {}
    for mat_name, material in materials.items():
        max_q = MATERIAL_MAX_HEAT_FLUX.get(mat_name, 10.0) * 1e6
        use_heat_flux = min(10e6, max_q * 0.8)  # 80% of max for safety
        print(f"\nCooling optimization for {MATERIAL_LABELS.get(mat_name, mat_name)} at {use_heat_flux/1e6:.1f} MW/m²")
        mat_results = cooling_optimization_comparison(
            {mat_name: material}, heat_flux=use_heat_flux, coolant_temp=coolant_temp
        )
        all_results['cooling'].update(mat_results)
    
    # 5. Uncertainty quantification (use material-appropriate heat flux)
    all_results['uq'] = {}
    for mat_name, material in materials.items():
        max_q = MATERIAL_MAX_HEAT_FLUX.get(mat_name, 10.0) * 1e6
        use_heat_flux = min(10e6, max_q * 0.8)  # 80% of max for safety
        print(f"\nUQ analysis for {MATERIAL_LABELS.get(mat_name, mat_name)} at {use_heat_flux/1e6:.1f} MW/m²")
        mat_results = uq_comparison(
            {mat_name: material}, heat_flux_mean=use_heat_flux, h_mean=h_default
        )
        all_results['uq'].update(mat_results)
    
    # 6. Integrated lifetime analysis (use material-appropriate heat flux)
    all_results['lifetime'] = {}
    for mat_name, material in materials.items():
        max_q = MATERIAL_MAX_HEAT_FLUX.get(mat_name, 10.0) * 1e6
        use_heat_flux = min(10e6, max_q * 0.8)  # 80% of max for safety
        print(f"\nLifetime analysis for {MATERIAL_LABELS.get(mat_name, mat_name)} at {use_heat_flux/1e6:.1f} MW/m²")
        mat_results = integrated_lifetime_analysis(
            {mat_name: material}, heat_flux=use_heat_flux, coolant_temp=coolant_temp,
            neutron_flux=neutron_flux, h=h_default
        )
        all_results['lifetime'].update(mat_results)
    
    # Create visualizations
    create_comprehensive_visualizations(all_results, results_dir)
    
    print("\n" + "="*80)
    print("KABUKI TEST CASE COMPLETE")
    print("="*80)
    print(f"\nAll results saved to: {results_dir}")
    print("\nNext steps:")
    print("  1. Review generated figures in results/ directory")
    print("  2. Generate research report (kabuki_case_research_report.md)")
    print("  3. Update README.md with test case documentation")

