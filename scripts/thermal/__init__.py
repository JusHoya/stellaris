"""
Thermal Analysis Tools for Fusion Power Plant Models

This package provides comprehensive thermal analysis capabilities for fusion reactor
first wall components, including steady-state analysis, transient analysis, neutron
damage modeling, cooling optimization, and uncertainty quantification.
"""

__version__ = "1.0.0"

# Import main analysis modules
from .analysis.steady_state import analyze_steady_state, SteadyStateResult
from .analysis.transient import analyze_startup, analyze_shutdown, analyze_transient, TransientResult
from .analysis.neutron_damage import calculate_damage, predict_lifetime, calculate_damage_history, NeutronDamageResult
from .analysis.cooling_optimization import optimize_cooling_channel, CoolingOptimizationResult
from .analysis.uncertainty_quantification import UncertaintyQuantification

# Import data libraries
from .data.material_library import MaterialLibrary
from .data.coolant_library import CoolantLibrary

# Import utilities
from .utils.visualization import plot_temperature_profile, plot_damage_history, plot_optimization_results
from .utils.data_processing import analyze_results, compare_results

__all__ = [
    # Analysis functions
    'analyze_steady_state',
    'SteadyStateResult',
    'analyze_startup',
    'analyze_shutdown',
    'analyze_transient',
    'TransientResult',
    'calculate_damage',
    'predict_lifetime',
    'calculate_damage_history',
    'NeutronDamageResult',
    'optimize_cooling_channel',
    'CoolingOptimizationResult',
    'UncertaintyQuantification',
    # Data libraries
    'MaterialLibrary',
    'CoolantLibrary',
    # Utilities
    'plot_temperature_profile',
    'plot_damage_history',
    'plot_optimization_results',
    'analyze_results',
    'compare_results',
]

