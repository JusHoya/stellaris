"""
Example integration with analytical fusion power plant model.

This example demonstrates how to use the thermal analysis tools
as part of a larger fusion power plant model.
"""

import sys
from pathlib import Path
from dataclasses import dataclass
from typing import Optional

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from thermal.analysis.steady_state import analyze_steady_state
from thermal.analysis.transient import analyze_startup, analyze_shutdown
from thermal.analysis.neutron_damage import calculate_damage, predict_lifetime
from thermal.analysis.cooling_optimization import optimize_cooling_channel


@dataclass
class FirstWallComponent:
    """Represents a first wall component in a fusion power plant."""
    material_file: str
    material_name: str
    thickness: float
    heat_transfer_coefficient: float
    coolant_type: str = 'helium'
    
    def analyze_steady_state(self, heat_flux: float, coolant_temp: float):
        """Run steady-state thermal analysis."""
        return analyze_steady_state(
            heat_flux=heat_flux,
            coolant_temp=coolant_temp,
            material_file=self.material_file,
            material_name=self.material_name,
            h=self.heat_transfer_coefficient,
            thickness=self.thickness
        )
    
    def analyze_startup(self, initial_temp: float, heat_flux: float, 
                       coolant_temp: float, total_time: float):
        """Run startup transient analysis."""
        return analyze_startup(
            initial_temp=initial_temp,
            heat_flux=heat_flux,
            coolant_temp=coolant_temp,
            total_time=total_time,
            material_file=self.material_file,
            material_name=self.material_name,
            h=self.heat_transfer_coefficient,
            thickness=self.thickness
        )
    
    def check_lifetime(self, neutron_flux: float) -> float:
        """Check component lifetime based on neutron flux."""
        return predict_lifetime(neutron_flux, material=self.material_name.split('_')[0])


class FusionPowerPlantModel:
    """Simplified fusion power plant model using thermal analysis tools."""
    
    def __init__(self):
        """Initialize power plant model."""
        self.first_wall = FirstWallComponent(
            material_file='tungsten_properties.json',
            material_name='tungsten',
            thickness=0.01,  # 1 cm
            heat_transfer_coefficient=11000.0  # 11 kW/m²·K
        )
        self.neutron_flux = 1e18  # n/m²·s
        self.operating_heat_flux = 10e6  # 10 MW/m²
        self.coolant_temp = 300.0  # 300°C
    
    def run_operational_analysis(self):
        """Run operational thermal analysis."""
        print("Running operational thermal analysis...")
        result = self.first_wall.analyze_steady_state(
            heat_flux=self.operating_heat_flux,
            coolant_temp=self.coolant_temp
        )
        
        print(f"  Maximum temperature: {result.max_temperature:.2f}°C")
        print(f"  Back surface temperature: {result.back_surface_temp:.2f}°C")
        
        return result
    
    def run_startup_analysis(self):
        """Run startup transient analysis."""
        print("Running startup analysis...")
        result = self.first_wall.analyze_startup(
            initial_temp=300.0,
            heat_flux=self.operating_heat_flux,
            coolant_temp=self.coolant_temp,
            total_time=100.0  # 100 seconds
        )
        
        print(f"  Final max temperature: {result.max_temperature_history[-1]:.2f}°C")
        print(f"  Startup time: {result.final_time:.1f} s")
        
        return result
    
    def check_component_lifetime(self):
        """Check first wall component lifetime."""
        print("Checking component lifetime...")
        lifetime_seconds = self.first_wall.check_lifetime(self.neutron_flux)
        lifetime_years = lifetime_seconds / (365.25 * 24 * 3600)
        
        print(f"  Predicted lifetime: {lifetime_years:.2f} years")
        
        return lifetime_years
    
    def optimize_cooling(self):
        """Optimize cooling channel design."""
        print("Optimizing cooling channel design...")
        result = optimize_cooling_channel(
            heat_flux=self.operating_heat_flux,
            coolant_temp=self.coolant_temp,
            material_file='tungsten_properties.json',
            material_name='tungsten',
            max_pressure_drop=2e6,  # 2 MPa
            max_pumping_power=500e3,  # 500 kW
            max_dT_coolant=500.0,  # 500 K
            verbose=False
        )
        
        print(f"  Optimal diameter: {result.optimal_diameter*1000:.2f} mm")
        print(f"  Optimal spacing: {result.optimal_spacing*1000:.2f} mm")
        print(f"  Optimal velocity: {result.optimal_velocity:.2f} m/s")
        print(f"  Minimum temperature: {result.min_temperature:.2f}°C")
        
        return result


def main():
    """Run power plant integration example."""
    print("=" * 70)
    print("Fusion Power Plant Integration Example")
    print("=" * 70)
    
    # Create power plant model
    plant = FusionPowerPlantModel()
    
    # Run operational analysis
    print("\n" + "-" * 70)
    operational_result = plant.run_operational_analysis()
    
    # Run startup analysis
    print("\n" + "-" * 70)
    startup_result = plant.run_startup_analysis()
    
    # Check lifetime
    print("\n" + "-" * 70)
    lifetime = plant.check_component_lifetime()
    
    # Optimize cooling
    print("\n" + "-" * 70)
    cooling_result = plant.optimize_cooling()
    
    # Summary
    print("\n" + "=" * 70)
    print("Power Plant Analysis Summary")
    print("=" * 70)
    print(f"Operational max temperature: {operational_result.max_temperature:.2f}°C")
    print(f"Startup final temperature: {startup_result.max_temperature_history[-1]:.2f}°C")
    print(f"Component lifetime: {lifetime:.2f} years")
    print(f"Optimal cooling min temperature: {cooling_result.min_temperature:.2f}°C")
    print("=" * 70)


if __name__ == '__main__':
    main()

