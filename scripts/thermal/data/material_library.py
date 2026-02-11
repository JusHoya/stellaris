"""
Material Library for loading and managing material properties.

This module provides functionality to load material properties from JSON files
and manage material property data for thermal analysis.
"""

import json
import os
from typing import Dict, Optional, List
from pathlib import Path

from .._cpp_module import get_thermal_analysis_py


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
                          If None, uses default location relative to this module.
        """
        if materials_dir is None:
            # Default to data/materials relative to this module
            current_dir = Path(__file__).parent
            materials_dir = str(current_dir / 'materials')
        
        self.materials_dir = Path(materials_dir)
        self._materials_cache: Dict[str, 'thermal_analysis_py.MaterialProperties'] = {}
        self._material_metadata: Dict[str, Dict] = {}
    
    def load_from_json(self, filename: str, material_name: Optional[str] = None):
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
        filepath = self.materials_dir / filename
        
        if not filepath.exists():
            raise FileNotFoundError(f"Material file not found: {filepath}")
        
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        # If material_name not specified, use first material in file
        if material_name is None:
            material_name = list(data.keys())[0]
        
        if material_name not in data:
            raise ValueError(f"Material '{material_name}' not found in {filename}")
        
        material_data = data[material_name]
        thermal_analysis_py = get_thermal_analysis_py()
        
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
            
            # Load specific heat capacity if available
            cp_coeffs = []
            if 'specific_heat' in material_data:
                cp_data = material_data['specific_heat']
                if cp_data.get('type') == 'polynomial':
                    cp_coeffs = cp_data['coefficients']
                elif cp_data.get('type') == 'constant':
                    cp_coeffs = [cp_data.get('value', 130.0)]
            
            # Load density if available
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
    
    def get_material(self, material_name: str):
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
    
    def list_material_files(self) -> List[str]:
        """
        List all JSON material files in the materials directory.
        
        Returns:
            List of filenames
        """
        if not self.materials_dir.exists():
            return []
        
        return [f.name for f in self.materials_dir.glob('*.json')]

