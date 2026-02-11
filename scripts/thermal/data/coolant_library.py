"""
Coolant Library for managing coolant properties.

This module provides access to coolant property data for cooling channel analysis.
"""

from typing import Optional, Dict
from .._cpp_module import get_thermal_analysis_py


class CoolantLibrary:
    """
    Library for managing coolant properties.
    
    Provides access to pre-configured coolants (helium, water, liquid metal)
    for cooling channel analysis.
    """
    
    def __init__(self):
        """Initialize coolant library."""
        self._coolants_cache: Dict[str, 'thermal_analysis_py.CoolantProperties'] = {}
    
    def get_coolant(self, coolant_type: str = 'helium'):
        """
        Get coolant properties object.
        
        Args:
            coolant_type: Coolant type ('helium', 'water', 'liquid_metal')
        
        Returns:
            CoolantProperties object
        
        Example:
            >>> library = CoolantLibrary()
            >>> helium = library.get_coolant('helium')
        """
        coolant_type = coolant_type.lower()
        
        # Check cache first
        if coolant_type in self._coolants_cache:
            return self._coolants_cache[coolant_type]
        
        thermal_analysis_py = get_thermal_analysis_py()
        
        # Create coolant based on type
        if coolant_type == 'helium':
            coolant = thermal_analysis_py.CoolantProperties.helium()
        elif coolant_type == 'water':
            coolant = thermal_analysis_py.CoolantProperties.water()
        elif coolant_type == 'liquid_metal':
            coolant = thermal_analysis_py.CoolantProperties.liquid_metal()
        else:
            raise ValueError(f"Unknown coolant type: {coolant_type}. "
                           f"Use 'helium', 'water', or 'liquid_metal'")
        
        # Cache it
        self._coolants_cache[coolant_type] = coolant
        
        return coolant
    
    def list_available_coolants(self) -> list:
        """
        List available coolant types.
        
        Returns:
            List of coolant type names
        """
        return ['helium', 'water', 'liquid_metal']
    
    def get_coolant_info(self, coolant_type: str) -> Dict:
        """
        Get information about a coolant type.
        
        Args:
            coolant_type: Coolant type name
        
        Returns:
            Dictionary with coolant information
        """
        info = {
            'helium': {
                'name': 'Helium',
                'description': 'Pressurized helium gas, typically at 8 MPa',
                'typical_pressure': '8 MPa',
                'typical_temp_range': '300-600°C',
                'use_case': 'High-temperature applications, fusion reactors'
            },
            'water': {
                'name': 'Water',
                'description': 'Pressurized water',
                'typical_pressure': '15-20 MPa',
                'typical_temp_range': '200-350°C',
                'use_case': 'Moderate temperature applications'
            },
            'liquid_metal': {
                'name': 'Liquid Metal',
                'description': 'Liquid metal coolant (e.g., lithium-lead)',
                'typical_pressure': '0.1-1 MPa',
                'typical_temp_range': '300-500°C',
                'use_case': 'High-performance cooling'
            }
        }
        
        return info.get(coolant_type.lower(), {})

