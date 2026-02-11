"""
Uncertainty Quantification for fusion reactor thermal analysis.

This module provides Monte Carlo simulation and sensitivity analysis
to quantify uncertainty in thermal analysis outputs.
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import stats
from scipy.stats import norm, uniform, truncnorm
from typing import Dict, List, Tuple, Optional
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

from .._cpp_module import get_thermal_analysis_py
from ..data.material_library import MaterialLibrary
from .steady_state import analyze_steady_state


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
                 use_temp_dependent: bool = True,
                 h: float = 7000.0,
                 thickness: float = 0.01):
        """
        Initialize UQ framework.
        
        Args:
            material_file: Path to material JSON file
            material_name: Name of material in file
            use_temp_dependent: Use temperature-dependent properties
            h: Default heat transfer coefficient (W/m²·K)
            thickness: Default wall thickness (m)
        """
        self.material_file = material_file
        self.material_name = material_name
        self.use_temp_dependent = use_temp_dependent
        self.h_default = h
        self.thickness_default = thickness
        
        # Load material if provided
        if material_file:
            library = MaterialLibrary()
            self.material = library.load_from_json(material_file, material_name)
        else:
            self.material = None
        
        self.uncertain_params: Dict[str, UncertaintyDistribution] = {}
        self.mc_results: Optional[pd.DataFrame] = None
        self.sobol_results: Optional[Dict] = None
    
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
        """
        # Heat flux
        self.add_uncertain_parameter(
            'heat_flux',
            UncertaintyDistribution(
                'heat_flux',
                'truncated_normal',
                mean=heat_flux_mean,
                std=heat_flux_mean * heat_flux_std_pct / 100.0,
                lower=0.5 * heat_flux_mean,
                upper=1.5 * heat_flux_mean
            )
        )
        
        # Heat transfer coefficient
        self.add_uncertain_parameter(
            'h',
            UncertaintyDistribution(
                'h',
                'truncated_normal',
                mean=h_mean,
                std=h_mean * h_std_pct / 100.0,
                lower=8000.0,
                upper=18000.0
            )
        )
        
        # Wall thickness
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
        
        # Coolant temperature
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
        
        for i in range(n_samples):
            if (i + 1) % 100 == 0:
                print(f"  Progress: {i+1}/{n_samples} ({100*(i+1)/n_samples:.1f}%)")
            
            # Extract parameter values for this sample
            params = {name: samples[name][i] for name in self.uncertain_params.keys()}
            
            # Get sample-specific parameters
            sample_h = params.get('h', self.h_default)
            sample_thickness = params.get('thickness', self.thickness_default)
            sample_heat_flux = params.get('heat_flux', 10e6)
            sample_coolant_temp = params.get('coolant_temp', 300.0)
            
            # Run analysis
            try:
                result = analyze_steady_state(
                    heat_flux=sample_heat_flux,
                    coolant_temp=sample_coolant_temp,
                    material=self.material,
                    material_file=self.material_file,
                    material_name=self.material_name,
                    h=sample_h,
                    thickness=sample_thickness,
                    use_temp_dependent=self.use_temp_dependent
                )
                
                # Store results
                sample_result = params.copy()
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
        """Compute statistical summary of Monte Carlo results."""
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
                }
        
        # Probability of exceeding material limits
        if 'max_temperature' in self.mc_results.columns:
            temp_limit_2000 = (self.mc_results['max_temperature'] > 2000).mean()
            temp_limit_2500 = (self.mc_results['max_temperature'] > 2500).mean()
            stats_dict['probability_exceeds_2000C'] = float(temp_limit_2000)
            stats_dict['probability_exceeds_2500C'] = float(temp_limit_2500)
        
        return stats_dict
    
    def sobol_sensitivity_analysis(self, n_samples: int = 512) -> Dict:
        """
        Perform Sobol global sensitivity analysis.
        
        Args:
            n_samples: Base number of samples (actual samples = n_samples * (2*D + 2))
        
        Returns:
            Dictionary with Sobol indices
        """
        if not SALIB_AVAILABLE:
            raise ImportError("SALib is required for Sobol analysis. Install with: pip install SALib")
        
        if not self.uncertain_params:
            raise ValueError("No uncertain parameters defined.")
        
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
            if dist.distribution_type in ['normal', 'truncated_normal']:
                mean = dist.params['mean']
                std = dist.params['std']
                problem['bounds'].append([mean - 3*std, mean + 3*std])
            elif dist.distribution_type == 'uniform':
                problem['bounds'].append([dist.params['low'], dist.params['high']])
            else:
                mean = dist.params.get('mean', 1.0)
                problem['bounds'].append([0.5*mean, 1.5*mean])
        
        # Generate Saltelli samples
        param_values = saltelli.sample(problem, n_samples, calc_second_order=True)
        
        # Run model for each sample
        print(f"Running Sobol sensitivity analysis ({len(param_values)} samples)...")
        Y = []
        
        for i, params in enumerate(param_values):
            if (i + 1) % 200 == 0:
                print(f"  Progress: {i+1}/{len(param_values)} ({100*(i+1)/len(param_values):.1f}%)")
            
            # Map parameters to dictionary
            param_dict = {name: params[j] for j, name in enumerate(param_names)}
            
            try:
                sample_h = param_dict.get('h', self.h_default)
                sample_thickness = param_dict.get('thickness', self.thickness_default)
                sample_heat_flux = param_dict.get('heat_flux', 10e6)
                sample_coolant_temp = param_dict.get('coolant_temp', 300.0)
                
                result = analyze_steady_state(
                    heat_flux=sample_heat_flux,
                    coolant_temp=sample_coolant_temp,
                    material=self.material,
                    material_file=self.material_file,
                    material_name=self.material_name,
                    h=sample_h,
                    thickness=sample_thickness,
                    use_temp_dependent=self.use_temp_dependent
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
        """Create comprehensive uncertainty propagation visualization."""
        if self.mc_results is None:
            raise ValueError("No Monte Carlo results available.")
        
        fig = plt.figure(figsize=figsize)
        gs = fig.add_gridspec(3, 3, hspace=0.3, wspace=0.3)
        
        # Input distributions
        ax1 = fig.add_subplot(gs[0, 0])
        for name, dist in self.uncertain_params.items():
            if name in self.mc_results.columns:
                ax1.hist(self.mc_results[name], bins=30, alpha=0.6, label=name, density=True)
        ax1.set_xlabel('Parameter Value')
        ax1.set_ylabel('Probability Density')
        ax1.set_title('Input Parameter Distributions')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # Output distribution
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
        
        # Scatter plots and other visualizations...
        # (Additional plotting code similar to original)
        
        plt.suptitle('Uncertainty Quantification: Fusion Reactor First Wall Thermal Analysis',
                    fontsize=14, fontweight='bold', y=0.995)
        
        if output_dir:
            output_path = Path(output_dir) / 'uncertainty_quantification.png'
            output_path.parent.mkdir(parents=True, exist_ok=True)
            plt.savefig(output_path, dpi=300, bbox_inches='tight')
            print(f"Plot saved to {output_path}")
        
        return fig
    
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
        
        if 'max_temperature' in stats:
            t_stats = stats['max_temperature']
            print(f"\nMax Temperature Statistics:")
            print(f"  Mean:        {t_stats['mean']:.2f} °C")
            print(f"  Std Dev:     {t_stats['std']:.2f} °C")
            print(f"  5th %ile:    {t_stats['q5']:.2f} °C")
            print(f"  95th %ile:   {t_stats['q95']:.2f} °C")
        
        print(f"\nProbability of Exceeding Limits:")
        print(f"  P(T_max > 2000°C): {stats.get('probability_exceeds_2000C', 0):.2%}")
        print(f"  P(T_max > 2500°C): {stats.get('probability_exceeds_2500C', 0):.2%}")
        
        if self.sobol_results:
            print(f"\nSensitivity Analysis (Sobol Indices):")
            for name, value in self.sobol_results['S1'].items():
                print(f"  {name:15s}: {value:.4f}")
        
        print("="*70 + "\n")

