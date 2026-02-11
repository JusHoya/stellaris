"""
Material Library for loading and managing material properties from files.

Phase 3: Data Management
- Load material properties from JSON/CSV files
- Support multiple materials
- Validate temperature ranges
"""

import json
import os
from typing import Dict, Optional, List
import thermal_analysis_py


class MaterialLibrary:
    """
    Library for loading and managing material properties from data files.
    
    Supports loading materials from JSON files with validation.
    """
    
    def __init__(self, materials_dir: Optional[str] = None):
        """
        Initialize material library.
        
        Args:
            materials_dir: Directory containing material property files.
                          If None, uses default location.
        """
        if materials_dir is None:
            # Default to data/input/materials relative to project root
            # material_library.py is at: heat_flux_on_wall_tungsten/calculations/python/
            # We need: heat_flux_on_wall_tungsten/data/input/materials/
            current_dir = os.path.dirname(os.path.abspath(__file__))
            # Go up 2 levels: calculations/python -> calculations -> heat_flux_on_wall_tungsten
            project_root = os.path.dirname(os.path.dirname(current_dir))
            materials_dir = os.path.join(project_root, 'data', 'input', 'materials')

        
        self.materials_dir = materials_dir
        self._materials_cache: Dict[str, thermal_analysis_py.MaterialProperties] = {}
        self._material_metadata: Dict[str, Dict] = {}
    
    def load_from_json(self, filename: str, material_name: Optional[str] = None) -> thermal_analysis_py.MaterialProperties:
        """
        Load material properties from JSON file.
        
        Args:
            filename: JSON filename (e.g., 'tungsten_properties.json')
            material_name: Name of material in JSON file. If None, uses first material found.
        
        Returns:
            MaterialProperties object
        
        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If JSON structure is invalid
        """
        filepath = os.path.join(self.materials_dir, filename)
        
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Material file not found: {filepath}")
        
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        # If material_name not specified, use first material in file
        if material_name is None:
            material_name = list(data.keys())[0]
        
        if material_name not in data:
            raise ValueError(f"Material '{material_name}' not found in {filename}")
        
        material_data = data[material_name]
        
        # Validate and extract thermal conductivity data
        if 'thermal_conductivity' not in material_data:
            raise ValueError(f"Missing 'thermal_conductivity' in material data for {material_name}")
        
        k_data = material_data['thermal_conductivity']
        
        # Check if polynomial or constant
        if k_data.get('type') == 'polynomial':
            coeffs = k_data['coefficients']
            if not isinstance(coeffs, list) or len(coeffs) == 0:
                raise ValueError(f"Invalid polynomial coefficients for {material_name}")
            
            temp_range = k_data.get('temperature_range', {})
            T_min = temp_range.get('min', 300.0)
            T_max = temp_range.get('max', 2500.0)
            
            # Phase 4: Load specific heat capacity if available
            cp_coeffs = []
            if 'specific_heat' in material_data:
                cp_data = material_data['specific_heat']
                if cp_data.get('type') == 'polynomial':
                    cp_coeffs = cp_data['coefficients']
                elif cp_data.get('type') == 'constant':
                    cp_coeffs = [cp_data.get('value', 130.0)]
            
            # Phase 4: Load density if available
            rho_coeffs = []
            if 'density' in material_data:
                rho_data = material_data['density']
                if rho_data.get('type') == 'polynomial':
                    rho_coeffs = rho_data['coefficients']
                elif rho_data.get('type') == 'constant':
                    rho_coeffs = [rho_data.get('value', 19300.0)]
            
            # Create material properties with extended properties
            if cp_coeffs or rho_coeffs:
                material = thermal_analysis_py.MaterialProperties(
                    coeffs, cp_coeffs, rho_coeffs, T_min, T_max, material_name
                )
            else:
                material = thermal_analysis_py.MaterialProperties(
                    coeffs, T_min, T_max, material_name
                )
            
        elif k_data.get('type') == 'constant':
            k_value = k_data.get('value', 170.0)
            material = thermal_analysis_py.MaterialProperties(k_value, material_name)
            
        else:
            raise ValueError(f"Unknown thermal conductivity type for {material_name}: {k_data.get('type')}")
        
        # Cache material and metadata
        self._materials_cache[material_name] = material
        self._material_metadata[material_name] = {
            'source_file': filename,
            'notes': material_data.get('notes', ''),
            'reference': k_data.get('reference', '')
        }
        
        return material
    
    def get_material(self, material_name: str) -> Optional[thermal_analysis_py.MaterialProperties]:
        """
        Get material from cache.
        
        Args:
            material_name: Name of material
        
        Returns:
            MaterialProperties if found, None otherwise
        """
        return self._materials_cache.get(material_name)
    
    def list_available_materials(self) -> List[str]:
        """
        List all materials in the cache.
        
        Returns:
            List of material names
        """
        return list(self._materials_cache.keys())
    
    def get_material_metadata(self, material_name: str) -> Optional[Dict]:
        """
        Get metadata for a material.
        
        Args:
            material_name: Name of material
        
        Returns:
            Dictionary with metadata, or None if not found
        """
        return self._material_metadata.get(material_name)
    
    def validate_temperature_range(self, material: thermal_analysis_py.MaterialProperties, 
                                   T_min: float, T_max: float) -> tuple[bool, Optional[str]]:
        """
        Validate that temperature range is within material's valid range.
        
        Args:
            material: MaterialProperties object
            T_min: Minimum temperature (Kelvin)
            T_max: Maximum temperature (Kelvin)
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        # Get material's valid range (would need to add getters to MaterialProperties)
        # For now, we'll use a reasonable default check
        if T_min < 0 or T_max > 5000:
            return False, f"Temperature range [{T_min}, {T_max}] K is outside reasonable bounds [0, 5000] K"
        
        if T_min >= T_max:
            return False, f"Invalid temperature range: min ({T_min} K) >= max ({T_max} K)"
        
        # Check if material properties are valid at these temperatures
        try:
            k_min = material.thermal_conductivity(T_min)
            k_max = material.thermal_conductivity(T_max)
            
            if k_min <= 0 or k_max <= 0:
                return False, f"Material has invalid thermal conductivity at temperature range [{T_min}, {T_max}] K"
        
        except Exception as e:
            return False, f"Error validating material at temperature range: {str(e)}"
        
        return True, None
    
    def load_all_materials_from_file(self, filename: str) -> Dict[str, thermal_analysis_py.MaterialProperties]:
        """
        Load all materials from a JSON file.
        
        Args:
            filename: JSON filename
        
        Returns:
            Dictionary mapping material names to MaterialProperties objects
        """
        filepath = os.path.join(self.materials_dir, filename)
        
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Material file not found: {filepath}")
        
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        materials = {}
        for material_name in data.keys():
            materials[material_name] = self.load_from_json(filename, material_name)
        
        return materials