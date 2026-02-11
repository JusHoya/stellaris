"""
Uncertainty Quantification (UQ) for Fusion Reactor Thermal Analysis.

This module provides comprehensive uncertainty quantification capabilities including:
- Monte Carlo simulation
- Global sensitivity analysis (Sobol indices)
- Statistical analysis of outputs
- Probability of failure calculations
- Uncertainty propagation visualization
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import stats
from scipy.stats import norm, uniform, truncnorm
from typing import Dict, List, Tuple, Optional, Callable
import warnings
from pathlib import Path

# Try to import SALib for Sobol sensitivity analysis
try:
    from SALib.sample import saltelli
    from SALib.analyze import sobol
    SALIB_AVAILABLE = True
except ImportError:
    SALIB_AVAILABLE = False
    warnings.warn("SALib not available. Install with: pip install SALib. Sobol analysis will be disabled.")

from thermal_analysis import ThermalAnalysis, MaterialLibrary


class UncertaintyDistribution:
    """Represents a probability distribution for an uncertain parameter."""
    
    def __init__(self, name: str, distribution_type: str, **params):
        """
        Initialize uncertainty distribution.
        
        Args:
            name: Parameter name
            distribution_type: 'normal', 'uniform', 'truncated_normal', 'lognormal'
            **params: Distribution parameters
                - normal: mean, std
                - uniform: low, high
                - truncated_normal: mean, std, lower, upper
                - lognormal: mean, std (of underlying normal)
        """
        self.name = name
        self.distribution_type = distribution_type
        self.params = params
        
        if distribution_type == 'normal':
            self.dist = norm(loc=params['mean'], scale=params['std'])
        elif distribution_type == 'uniform':
            self.dist = uniform(loc=params['low'], scale=params['high'] - params['low'])
        elif distribution_type == 'truncated_normal':
            a = (params['lower'] - params['mean']) / params['std']
            b = (params['upper'] - params['mean']) / params['std']
            self.dist = truncnorm(a=a, b=b, loc=params['mean'], scale=params['std'])
        elif distribution_type == 'lognormal':
            # Convert mean/std to lognormal parameters
            mu = np.log(params['mean']**2 / np.sqrt(params['std']**2 + params['mean']**2))
            sigma = np.sqrt(np.log(1 + params['std']**2 / params['mean']**2))
            self.dist = stats.lognorm(s=sigma, scale=np.exp(mu))
        else:
            raise ValueError(f"Unknown distribution type: {distribution_type}")
    
    def sample(self, n: int) -> np.ndarray:
        """Sample n values from the distribution."""
        return self.dist.rvs(size=n)
    
    def pdf(self, x: np.ndarray) -> np.ndarray:
        """Probability density function."""
        return self.dist.pdf(x)
    
    def cdf(self, x: np.ndarray) -> np.ndarray:
        """Cumulative distribution function."""
        return self.dist.cdf(x)


class UncertaintyQuantification:
    """
    Uncertainty Quantification framework for thermal analysis.
    
    Performs Monte Carlo simulation and sensitivity analysis to quantify
    uncertainty in thermal analysis outputs due to uncertain input parameters.
    """
    
    def __init__(self, 
                 material_file: Optional[str] = None,
                 material_name: Optional[str] = None,
                 use_temp_dependent: bool = True):
        """
        Initialize UQ framework.
        
        Args:
            material_file: Path to material JSON file
            material_name: Name of material in file
            use_temp_dependent: Use temperature-dependent properties
        """
        # Load material if provided
        if material_file:
            library = MaterialLibrary()
            material = library.load_from_json(material_file, material_name)
            self.analyzer = ThermalAnalysis(material=material, use_temp_dependent=use_temp_dependent)
        else:
            self.analyzer = ThermalAnalysis(use_temp_dependent=use_temp_dependent)
        
        self.uncertain_params: Dict[str, UncertaintyDistribution] = {}
        self.mc_results: Optional[pd.DataFrame] = None
        self.sobol_results: Optional[Dict] = None
    
    def _create_analyzer_with_params(self, h_value: float, thickness_value: float) -> ThermalAnalysis:
        """
        Create a ThermalAnalysis instance using the same material/settings but
        with specific heat transfer coefficient and thickness.
        """
        # Access underlying analyzer properties
        base_props = self.analyzer.get_properties()
        # Reuse the same material and temp-dependent flag
        material = getattr(self.analyzer, 'material', None)
        use_td = getattr(self.analyzer, 'use_temp_dependent', True)
        # Build a new analyzer with sample-specific parameters
        return ThermalAnalysis(
            material=material,
            h=float(h_value) if h_value is not None else float(base_props['heat_transfer_coefficient']),
            thickness=float(thickness_value) if thickness_value is not None else float(base_props['thickness']),
            use_temp_dependent=use_td
        )
        
    def add_uncertain_parameter(self, name: str, distribution: UncertaintyDistribution):
        """Add an uncertain parameter to the UQ analysis."""
        self.uncertain_params[name] = distribution
    
    def set_default_uncertainties(self, 
                                   heat_flux_mean: float = 10e6,
                                   heat_flux_std_pct: float = 7.5,
                                   h_mean: float = 11000.0,
                                   h_std_pct: float = 15.0,
                                   thickness_mean: float = 0.01,
                                   thickness_std_pct: float = 3.0,
                                   coolant_temp_mean: float = 300.0,
                                   coolant_temp_std_pct: float = 5.0):
        """
        Set default uncertainty distributions based on fusion reactor literature.
        
        Args:
            heat_flux_mean: Mean heat flux (W/m²)
            heat_flux_std_pct: Standard deviation as percentage of mean
            h_mean: Mean heat transfer coefficient (W/m²·K)
            h_std_pct: Standard deviation as percentage of mean
            thickness_mean: Mean wall thickness (m)
            thickness_std_pct: Standard deviation as percentage of mean
            coolant_temp_mean: Mean coolant temperature (°C)
            coolant_temp_std_pct: Standard deviation as percentage of mean
        """
        # Heat flux: Normal distribution, truncated to positive values
        self.add_uncertain_parameter(
            'heat_flux',
            UncertaintyDistribution(
                'heat_flux',
                'truncated_normal',
                mean=heat_flux_mean,
                std=heat_flux_mean * heat_flux_std_pct / 100.0,
                lower=0.5 * heat_flux_mean,  # At least 50% of mean
                upper=1.5 * heat_flux_mean   # At most 150% of mean
            )
        )
        
        # Heat transfer coefficient: Normal distribution, truncated (literature-feasible range)
        self.add_uncertain_parameter(
            'h',
            UncertaintyDistribution(
                'h',
                'truncated_normal',
                mean=h_mean,
                std=h_mean * h_std_pct / 100.0,
                lower=8000.0,   # 8 kW/m²·K
                upper=18000.0   # 18 kW/m²·K
            )
        )
        
        # Wall thickness: Normal distribution, tightly truncated to manufacturing tolerance
        self.add_uncertain_parameter(
            'thickness',
            UncertaintyDistribution(
                'thickness',
                'truncated_normal',
                mean=thickness_mean,
                std=thickness_mean * thickness_std_pct / 100.0,
                lower=0.95 * thickness_mean,
                upper=1.05 * thickness_mean
            )
        )
        
        # Coolant temperature: Normal distribution
        self.add_uncertain_parameter(
            'coolant_temp',
            UncertaintyDistribution(
                'coolant_temp',
                'normal',
                mean=coolant_temp_mean,
                std=coolant_temp_mean * coolant_temp_std_pct / 100.0
            )
        )
    
    def monte_carlo_simulation(self, 
                               n_samples: int = 1000,
                               random_seed: Optional[int] = None) -> pd.DataFrame:
        """
        Perform Monte Carlo simulation.
        
        Args:
            n_samples: Number of Monte Carlo samples
            random_seed: Random seed for reproducibility
        
        Returns:
            DataFrame with input samples and output results
        """
        if random_seed is not None:
            np.random.seed(random_seed)
        
        if not self.uncertain_params:
            raise ValueError("No uncertain parameters defined. Use set_default_uncertainties() or add_uncertain_parameter()")
        
        # Sample uncertain parameters
        samples = {}
        for name, dist in self.uncertain_params.items():
            samples[name] = dist.sample(n_samples)
        
        # Run thermal analysis for each sample
        results = []
        print(f"Running Monte Carlo simulation with {n_samples} samples...")
        
        # Get base values for h and thickness from current analyzer
        base_props = self.analyzer.get_properties()
        base_h = base_props['heat_transfer_coefficient']
        base_thickness = base_props['thickness']
        
        for i in range(n_samples):
            if (i + 1) % 100 == 0:
                print(f"  Progress: {i+1}/{n_samples} ({100*(i+1)/n_samples:.1f}%)")
            
            # Extract parameter values for this sample
            params = {name: samples[name][i] for name in self.uncertain_params.keys()}
            
            # Build analyzer for this sample with sample-specific h / thickness
            sample_h = params.get('h', base_h)
            sample_thickness = params.get('thickness', base_thickness)
            sample_analyzer = self._create_analyzer_with_params(sample_h, sample_thickness)
            
            # Run analysis using sample-specific analyzer
            try:
                result = sample_analyzer.run_analysis(
                    heat_flux=params.get('heat_flux', 10e6),
                    coolant_temp=params.get('coolant_temp', 300.0)
                )
                
                # Store results
                sample_result = params.copy()
                # Ensure h and thickness are recorded even if not sampled
                sample_result['h'] = float(sample_h)
                sample_result['thickness'] = float(sample_thickness)
                sample_result['max_temperature'] = result.max_temperature
                sample_result['back_surface_temp'] = result.back_surface_temp
                sample_result['temperature_drop'] = result.temperature_drop
                sample_result['converged'] = result.converged
                sample_result['iterations'] = result.iterations
                
                results.append(sample_result)
            except Exception as e:
                warnings.warn(f"Sample {i} failed: {e}")
                continue
        
        self.mc_results = pd.DataFrame(results)
        print(f"Monte Carlo simulation completed. {len(self.mc_results)} successful samples.")
        
        return self.mc_results
    
    def compute_statistics(self) -> Dict:
        """
        Compute statistical summary of Monte Carlo results.
        
        Returns:
            Dictionary with statistical measures
        """
        if self.mc_results is None:
            raise ValueError("No Monte Carlo results available. Run monte_carlo_simulation() first.")
        
        stats_dict = {}
        
        for output in ['max_temperature', 'back_surface_temp', 'temperature_drop']:
            if output in self.mc_results.columns:
                values = self.mc_results[output]
                stats_dict[output] = {
                    'mean': float(values.mean()),
                    'std': float(values.std()),
                    'min': float(values.min()),
                    'max': float(values.max()),
                    'median': float(values.median()),
                    'q5': float(values.quantile(0.05)),
                    'q95': float(values.quantile(0.95)),
                    'q25': float(values.quantile(0.25)),
                    'q75': float(values.quantile(0.75)),
                }
        
        # Probability of exceeding material limits
        if 'max_temperature' in self.mc_results.columns:
            temp_limit_2000 = (self.mc_results['max_temperature'] > 2000).mean()
            temp_limit_2500 = (self.mc_results['max_temperature'] > 2500).mean()
            stats_dict['probability_exceeds_2000C'] = float(temp_limit_2000)
            stats_dict['probability_exceeds_2500C'] = float(temp_limit_2500)
        
        return stats_dict
    
    def sobol_sensitivity_analysis(self, n_samples: int = 1000) -> Dict:
        """
        Perform Sobol global sensitivity analysis.
        
        Args:
            n_samples: Base number of samples (actual samples = n_samples * (2*D + 2))
                      where D is number of parameters
        
        Returns:
            Dictionary with Sobol indices
        """
        if not SALIB_AVAILABLE:
            raise ImportError("SALib is required for Sobol analysis. Install with: pip install SALib")
        
        if not self.uncertain_params:
            raise ValueError("No uncertain parameters defined.")
        
        # Inform about Saltelli sequence recommendation (power of two)
        try:
            is_power_of_two = (n_samples & (n_samples - 1) == 0) and n_samples != 0
            if not is_power_of_two:
                print(f"Note: For Sobol' sequences, using n_samples as a power of two (e.g., 512, 1024) improves convergence. Current n_samples={n_samples}.")
        except Exception:
            pass
        
        # Define problem for SALib
        param_names = list(self.uncertain_params.keys())
        problem = {
            'num_vars': len(param_names),
            'names': param_names,
            'bounds': []
        }
        
        # Extract bounds from distributions
        for name in param_names:
            dist = self.uncertain_params[name]
            if dist.distribution_type == 'normal' or dist.distribution_type == 'truncated_normal':
                # Use ±3σ bounds for normal distributions
                mean = dist.params['mean']
                std = dist.params['std']
                problem['bounds'].append([mean - 3*std, mean + 3*std])
            elif dist.distribution_type == 'uniform':
                problem['bounds'].append([dist.params['low'], dist.params['high']])
            else:
                # Default: use mean ± 50%
                mean = dist.params.get('mean', 1.0)
                problem['bounds'].append([0.5*mean, 1.5*mean])
        
        # Generate Saltelli samples
        param_values = saltelli.sample(problem, n_samples, calc_second_order=True)
        
        # Run model for each sample
        print(f"Running Sobol sensitivity analysis ({len(param_values)} samples)...")
        Y = []
        # Get base values
        base_props = self.analyzer.get_properties()
        base_h = base_props['heat_transfer_coefficient']
        base_thickness = base_props['thickness']
        
        for i, params in enumerate(param_values):
            if (i + 1) % 200 == 0:
                print(f"  Progress: {i+1}/{len(param_values)} ({100*(i+1)/len(param_values):.1f}%)")
            
            # Map parameters to dictionary
            param_dict = {name: params[j] for j, name in enumerate(param_names)}
            
            try:
                # Create analyzer with sample-specific h and thickness if present
                sample_h = param_dict.get('h', base_h)
                sample_thickness = param_dict.get('thickness', base_thickness)
                sample_analyzer = self._create_analyzer_with_params(sample_h, sample_thickness)
                
                result = sample_analyzer.run_analysis(
                    heat_flux=param_dict.get('heat_flux', 10e6),
                    coolant_temp=param_dict.get('coolant_temp', 300.0)
                )
                Y.append(result.max_temperature)
            except Exception as e:
                warnings.warn(f"Sample {i} failed: {e}")
                Y.append(np.nan)
        
        # Analyze Sobol indices
        Y = np.array(Y)
        valid_mask = ~np.isnan(Y)
        
        if valid_mask.sum() < len(Y) * 0.9:
            warnings.warn(f"Only {valid_mask.sum()}/{len(Y)} samples succeeded. Results may be unreliable.")
        
        Si = sobol.analyze(problem, Y[valid_mask], calc_second_order=True)
        
        self.sobol_results = {
            'S1': {param_names[i]: Si['S1'][i] for i in range(len(param_names))},
            'ST': {param_names[i]: Si['ST'][i] for i in range(len(param_names))},
            'S2': Si['S2'],
            'problem': problem
        }
        
        return self.sobol_results
    
    def plot_uncertainty_propagation(self, 
                                    output_dir: Optional[str] = None,
                                    figsize: Tuple[int, int] = (14, 10)):
        """
        Create comprehensive uncertainty propagation visualization.
        
        Args:
            output_dir: Directory to save plots
            figsize: Figure size
        """
        if self.mc_results is None:
            raise ValueError("No Monte Carlo results available.")
        
        fig = plt.figure(figsize=figsize)
        gs = fig.add_gridspec(3, 3, hspace=0.3, wspace=0.3)
        
        # 1. Input parameter distributions
        ax1 = fig.add_subplot(gs[0, 0])
        for name, dist in self.uncertain_params.items():
            if name in self.mc_results.columns:
                ax1.hist(self.mc_results[name], bins=30, alpha=0.6, label=name, density=True)
        ax1.set_xlabel('Parameter Value')
        ax1.set_ylabel('Probability Density')
        ax1.set_title('Input Parameter Distributions')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # 2. Output distribution (max temperature)
        ax2 = fig.add_subplot(gs[0, 1])
        if 'max_temperature' in self.mc_results.columns:
            ax2.hist(self.mc_results['max_temperature'], bins=50, alpha=0.7, color='red', edgecolor='black')
            ax2.axvline(2000, color='orange', linestyle='--', linewidth=2, label='2000°C Limit')
            ax2.axvline(2500, color='red', linestyle='--', linewidth=2, label='2500°C Limit')
            ax2.set_xlabel('Max Temperature (°C)')
            ax2.set_ylabel('Frequency')
            ax2.set_title('Max Temperature Distribution')
            ax2.legend()
            ax2.grid(True, alpha=0.3)
        
        # 3. Scatter: Heat flux vs Max temperature
        ax3 = fig.add_subplot(gs[0, 2])
        if 'heat_flux' in self.mc_results.columns and 'max_temperature' in self.mc_results.columns:
            ax3.scatter(self.mc_results['heat_flux']/1e6, self.mc_results['max_temperature'],
                       alpha=0.5, s=10)
            ax3.set_xlabel('Heat Flux (MW/m²)')
            ax3.set_ylabel('Max Temperature (°C)')
            ax3.set_title('Heat Flux vs Max Temperature')
            ax3.grid(True, alpha=0.3)
        
        # 4. Scatter: h vs Max temperature
        ax4 = fig.add_subplot(gs[1, 0])
        if 'h' in self.mc_results.columns and 'max_temperature' in self.mc_results.columns:
            ax4.scatter(self.mc_results['h']/1000, self.mc_results['max_temperature'],
                       alpha=0.5, s=10, color='green')
            ax4.set_xlabel('Heat Transfer Coeff. (kW/m²·K)')
            ax4.set_ylabel('Max Temperature (°C)')
            ax4.set_title('h vs Max Temperature')
            ax4.grid(True, alpha=0.3)
        
        # 5. Cumulative distribution function
        ax5 = fig.add_subplot(gs[1, 1])
        if 'max_temperature' in self.mc_results.columns:
            sorted_temps = np.sort(self.mc_results['max_temperature'])
            p = np.arange(1, len(sorted_temps) + 1) / len(sorted_temps)
            ax5.plot(sorted_temps, p, linewidth=2)
            ax5.axvline(2000, color='orange', linestyle='--', linewidth=2)
            ax5.axvline(2500, color='red', linestyle='--', linewidth=2)
            ax5.set_xlabel('Max Temperature (°C)')
            ax5.set_ylabel('Cumulative Probability')
            ax5.set_title('Cumulative Distribution Function')
            ax5.grid(True, alpha=0.3)
        
        # 6. Box plot of outputs
        ax6 = fig.add_subplot(gs[1, 2])
        output_cols = ['max_temperature', 'back_surface_temp', 'temperature_drop']
        output_data = [self.mc_results[col].values for col in output_cols if col in self.mc_results.columns]
        if output_data:
            ax6.boxplot(output_data, labels=[col.replace('_', ' ').title() for col in output_cols if col in self.mc_results.columns])
            ax6.set_ylabel('Temperature (°C)')
            ax6.set_title('Output Statistics')
            ax6.grid(True, alpha=0.3, axis='y')
        
        # 7. Sobol sensitivity indices (if available)
        ax7 = fig.add_subplot(gs[2, :])
        if self.sobol_results:
            param_names = list(self.sobol_results['S1'].keys())
            S1_values = [self.sobol_results['S1'][name] for name in param_names]
            ST_values = [self.sobol_results['ST'][name] for name in param_names]
            
            x = np.arange(len(param_names))
            width = 0.35
            ax7.bar(x - width/2, S1_values, width, label='First-order (S1)', alpha=0.8)
            ax7.bar(x + width/2, ST_values, width, label='Total-effect (ST)', alpha=0.8)
            ax7.set_xlabel('Parameter')
            ax7.set_ylabel('Sobol Index')
            ax7.set_title('Global Sensitivity Analysis (Sobol Indices)')
            ax7.set_xticks(x)
            ax7.set_xticklabels(param_names, rotation=45, ha='right')
            ax7.legend()
            ax7.grid(True, alpha=0.3, axis='y')
        else:
            ax7.text(0.5, 0.5, 'Run sobol_sensitivity_analysis() to see sensitivity indices',
                    ha='center', va='center', transform=ax7.transAxes, fontsize=12)
            ax7.set_title('Sensitivity Analysis (Not Available)')
        
        plt.suptitle('Uncertainty Quantification: Fusion Reactor First Wall Thermal Analysis',
                    fontsize=14, fontweight='bold', y=0.995)
        
        if output_dir:
            output_path = Path(output_dir) / 'uncertainty_quantification.png'
            output_path.parent.mkdir(parents=True, exist_ok=True)
            plt.savefig(output_path, dpi=300, bbox_inches='tight')
            print(f"Plot saved to {output_path}")
        
        return fig
    
    def save_results(self, output_file: str):
        """Save Monte Carlo results to CSV."""
        if self.mc_results is None:
            raise ValueError("No results to save.")
        
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        self.mc_results.to_csv(output_path, index=False)
        print(f"Results saved to {output_path}")
    
    def print_summary(self):
        """Print summary of UQ analysis."""
        if self.mc_results is None:
            print("No Monte Carlo results available.")
            return
        
        stats = self.compute_statistics()
        
        print("\n" + "="*70)
        print("UNCERTAINTY QUANTIFICATION SUMMARY")
        print("="*70)
        
        print(f"\nMonte Carlo Samples: {len(self.mc_results)}")
        print(f"Uncertain Parameters: {', '.join(self.uncertain_params.keys())}")
        
        print("\n" + "-"*70)
        print("MAXIMUM TEMPERATURE STATISTICS")
        print("-"*70)
        if 'max_temperature' in stats:
            t_stats = stats['max_temperature']
            print(f"  Mean:        {t_stats['mean']:.2f} °C")
            print(f"  Std Dev:     {t_stats['std']:.2f} °C")
            print(f"  Median:      {t_stats['median']:.2f} °C")
            print(f"  5th %ile:    {t_stats['q5']:.2f} °C")
            print(f"  95th %ile:   {t_stats['q95']:.2f} °C")
            print(f"  Min:         {t_stats['min']:.2f} °C")
            print(f"  Max:         {t_stats['max']:.2f} °C")
        
        print("\n" + "-"*70)
        print("PROBABILITY OF EXCEEDING MATERIAL LIMITS")
        print("-"*70)
        print(f"  P(T_max > 2000°C): {stats.get('probability_exceeds_2000C', 0):.2%}")
        print(f"  P(T_max > 2500°C): {stats.get('probability_exceeds_2500C', 0):.2%}")
        
        if self.sobol_results:
            print("\n" + "-"*70)
            print("GLOBAL SENSITIVITY ANALYSIS (Sobol Indices)")
            print("-"*70)
            print("  First-order indices (S1) - direct parameter effects:")
            for name, value in self.sobol_results['S1'].items():
                print(f"    {name:15s}: {value:.4f}")
            print("\n  Total-effect indices (ST) - including interactions:")
            for name, value in self.sobol_results['ST'].items():
                print(f"    {name:15s}: {value:.4f}")
        
        print("="*70 + "\n")