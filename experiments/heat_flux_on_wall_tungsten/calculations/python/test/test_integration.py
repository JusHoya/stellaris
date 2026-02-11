"""
Integration test script for C++ backend / Python frontend.

This script tests:
1. Direct C++ module import
2. Python wrapper functionality
3. Data exchange between C++ and Python
4. Result validation
"""

import sys
import os
from pathlib import Path

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))

print("=" * 60)
print("Testing C++ Backend / Python Frontend Integration")
print("=" * 60)

# Test 1: Direct C++ module import
print("\n[Test 1] Testing direct C++ module import...")
try:
    import thermal_analysis_py
    print("✓ Successfully imported thermal_analysis_py")
    
    # Check module attributes
    print(f"  - Module: {thermal_analysis_py}")
    print(f"  - Has ThermalAnalyzer: {hasattr(thermal_analysis_py, 'ThermalAnalyzer')}")
    print(f"  - Has ThermalResult: {hasattr(thermal_analysis_py, 'ThermalResult')}")
except ImportError as e:
    print(f"✗ Failed to import: {e}")
    sys.exit(1)

# Test 2: Create C++ analyzer directly
print("\n[Test 2] Testing C++ ThermalAnalyzer creation...")
try:
    analyzer_cpp = thermal_analysis_py.ThermalAnalyzer(170.0, 7000.0, 0.01)
    print("✓ Created ThermalAnalyzer")
    print(f"  - k: {analyzer_cpp.get_thermal_conductivity()} W/m·K")
    print(f"  - h: {analyzer_cpp.get_heat_transfer_coefficient()} W/m²·K")
    print(f"  - thickness: {analyzer_cpp.get_thickness()} m")
except Exception as e:
    print(f"✗ Failed: {e}")
    sys.exit(1)

# Test 3: Run C++ analysis
print("\n[Test 3] Testing C++ analysis function...")
try:
    heat_flux = 10e6  # 10 MW/m²
    coolant_temp = 300  # 300°C
    
    result_cpp = analyzer_cpp.analyze(heat_flux, coolant_temp)
    print("✓ Analysis completed")
    print(f"  - Max Temperature: {result_cpp.max_temperature:.2f}°C")
    print(f"  - Back Surface Temp: {result_cpp.back_surface_temp:.2f}°C")
    print(f"  - Temperature Drop: {result_cpp.temperature_drop:.2f}°C")
    print(f"  - Profile Points: {len(result_cpp.temperature_profile)}")
    
    # Validate results (expected values for given inputs)
    expected_max = 2316.8  # Approximate expected value
    if abs(result_cpp.max_temperature - expected_max) < 10:
        print(f"  ✓ Result within expected range ({expected_max}°C ± 10°C)")
    else:
        print(f"  ⚠ Result differs from expected ({expected_max}°C)")
except Exception as e:
    print(f"✗ Failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Test 4: Python wrapper import
print("\n[Test 4] Testing Python wrapper import...")
try:
    from thermal_analysis import ThermalAnalysis, ThermalResult
    print("✓ Successfully imported Python wrapper")
except ImportError as e:
    print(f"✗ Failed to import wrapper: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Test 5: Python wrapper functionality
print("\n[Test 5] Testing Python wrapper functionality...")
try:
    analyzer = ThermalAnalysis(k=170.0, h=7000.0, thickness=0.01)
    print("✓ Created ThermalAnalysis wrapper")
    
    result = analyzer.run_analysis(heat_flux, coolant_temp)
    print("✓ Run analysis through wrapper")
    print(f"  - Result type: {type(result)}")
    print(f"  - Max Temperature: {result.max_temperature:.2f}°C")
    print(f"  - Profile type: {type(result.temperature_profile)}")
    print(f"  - Profile shape: {result.temperature_profile.shape}")
    
    # Test to_dict method
    result_dict = result.to_dict()
    print(f"  - to_dict() works: {isinstance(result_dict, dict)}")
except Exception as e:
    print(f"✗ Failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Test 6: Temperature profile computation
print("\n[Test 6] Testing temperature profile computation...")
try:
    profile = analyzer.compute_profile(heat_flux, coolant_temp, n_points=50)
    print(f"✓ Computed profile with {len(profile)} points")
    print(f"  - Profile min: {profile.min():.2f}°C")
    print(f"  - Profile max: {profile.max():.2f}°C")
    print(f"  - Profile is monotonic: {all(profile[i] >= profile[i+1] for i in range(len(profile)-1))}")
except Exception as e:
    print(f"✗ Failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Test 7: Save results
print("\n[Test 7] Testing save_results...")
try:
    test_output = Path(__file__).parent.parent / "results" / "test_output.csv"
    test_output.parent.mkdir(parents=True, exist_ok=True)
    
    analyzer.save_results(result, str(test_output))
    print(f"✓ Saved results to {test_output}")
    
    if test_output.exists():
        print(f"  - File exists: {test_output.stat().st_size} bytes")
    else:
        print("  ⚠ File not found after save")
except Exception as e:
    print(f"✗ Failed: {e}")
    import traceback
    traceback.print_exc()

# Test 8: Multiple analyses
print("\n[Test 8] Testing multiple analyses...")
try:
    heat_fluxes = [5e6, 10e6, 15e6]  # 5, 10, 15 MW/m²
    results = []
    
    for q in heat_fluxes:
        r = analyzer.run_analysis(q, coolant_temp)
        results.append(r)
        print(f"  - {q/1e6:.1f} MW/m² -> {r.max_temperature:.2f}°C")
    
    print(f"✓ Completed {len(results)} analyses")
    
    # Verify increasing heat flux increases temperature
    temps = [r.max_temperature for r in results]
    if all(temps[i] < temps[i+1] for i in range(len(temps)-1)):
        print("  ✓ Temperature increases with heat flux (as expected)")
    else:
        print("  ⚠ Unexpected temperature behavior")
except Exception as e:
    print(f"✗ Failed: {e}")
    import traceback
    traceback.print_exc()

# Test 9: NumPy array compatibility
print("\n[Test 9] Testing NumPy array compatibility...")
try:
    import numpy as np
    
    profile = result.temperature_profile
    print(f"✓ Profile is NumPy array: {isinstance(profile, np.ndarray)}")
    
    # Test NumPy operations
    mean_temp = np.mean(profile)
    std_temp = np.std(profile)
    print(f"  - Mean: {mean_temp:.2f}°C")
    print(f"  - Std: {std_temp:.2f}°C")
    print(f"  - NumPy operations work: ✓")
except Exception as e:
    print(f"✗ Failed: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
print("All tests completed!")
print("=" * 60)