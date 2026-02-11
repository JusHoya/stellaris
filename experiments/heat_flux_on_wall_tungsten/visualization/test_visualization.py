"""
Test visualization integration.
"""

import sys
from pathlib import Path

# Add calculations/python to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'calculations' / 'python'))

from plot_temperature import plot_temperature_profile, plot_heat_flux_sweep
import numpy as np

print("Testing visualization functions...")

# Test 1: Temperature profile plot
print("\n[Test 1] Creating temperature profile plot...")
try:
    fig1 = plot_temperature_profile(
        heat_flux=10e6,
        coolant_temp=300,
        save_path='../calculations/results/test_temp_profile.png'
    )
    print("✓ Temperature profile plot created")
except Exception as e:
    print(f"✗ Failed: {e}")
    import traceback
    traceback.print_exc()

# Test 2: Heat flux sweep plot
print("\n[Test 2] Creating heat flux sweep plot...")
try:
    heat_fluxes = np.linspace(1e6, 15e6, 10)
    fig2 = plot_heat_flux_sweep(
        coolant_temp=300,
        heat_fluxes=heat_fluxes,
        save_path='../calculations/results/test_heat_flux_sweep.png'
    )
    print("✓ Heat flux sweep plot created")
except Exception as e:
    print(f"✗ Failed: {e}")
    import traceback
    traceback.print_exc()

print("\nVisualization tests complete!")
print("Check ../calculations/results/ for output images")