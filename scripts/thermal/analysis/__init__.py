"""
Analysis modules for thermal calculations.
"""

from .steady_state import analyze_steady_state, SteadyStateResult
from .transient import analyze_startup, analyze_shutdown, analyze_transient, TransientResult
from .neutron_damage import calculate_damage, predict_lifetime, calculate_damage_history, NeutronDamageResult
from .cooling_optimization import optimize_cooling_channel, CoolingOptimizationResult
from .uncertainty_quantification import UncertaintyQuantification

__all__ = [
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
]

