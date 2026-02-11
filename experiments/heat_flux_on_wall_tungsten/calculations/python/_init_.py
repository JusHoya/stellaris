"""
Python interface for thermal analysis C++ backend.

Phase 3: Now includes material library for loading materials from files!
"""

from .thermal_analysis import ThermalAnalysis, ThermalResult
from .material_library import MaterialLibrary

__all__ = ['ThermalAnalysis', 'ThermalResult', 'MaterialLibrary']