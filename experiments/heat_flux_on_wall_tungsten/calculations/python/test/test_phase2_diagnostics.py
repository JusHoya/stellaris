"""Test Phase 2 enhanced solver diagnostics"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import thermal_analysis_py
import numpy as np
import matplotlib.pyplot as plt

def test_phase2_diagnostics():
    """Test Phase 2 enhanced solver features"""
    
    print("=== Phase 2: Enhanced Solver Diagnostics ===\n")
    
    # Create analyzer with diagnostics enabled
    material = thermal_analysis_py.MaterialProperties.tungsten()
    analyzer = thermal_analysis_py.ThermalAnalyzer(
        material, h=7000.0, thickness=0.01, use_temp_dependent=True
    )
    
    # Enable Phase 2 features
    analyzer.set_store_convergence_history(True)
    analyzer.set_adaptive_iteration(True)
    analyzer.set_max_iterations(30)
    analyzer.set_convergence_tolerance(1e-5)
    
    print("Solver Settings:")
    print(f"  Adaptive iteration: {analyzer.get_adaptive_iteration()}")
    print(f"  Convergence history: {analyzer.get_store_convergence_history()}")
    print(f"  Max iterations: 30")
    print(f"  Tolerance: 1e-5\n")
    
    # Run analysis
    heat_flux = 10e6
    coolant_temp = 300.0
    
    result = analyzer.analyze(heat_flux, coolant_temp)
    
    print("Results:")
    print(f"  Max temperature: {result.max_temperature:.2f}°C")
    print(f"  Back surface temp: {result.back_surface_temp:.2f}°C")
    print(f"  Temperature drop: {result.temperature_drop:.2f}°C")
    print(f"  Iterations: {result.iterations}")
    print(f"  Converged: {result.converged}")
    print(f"  Final error: {result.final_error:.2e}")
    
    # Plot convergence history
    if result.convergence_history:
        plt.figure(figsize=(12, 5))
        
        # Plot 1: Convergence history
        plt.subplot(1, 2, 1)
        iterations = range(1, len(result.convergence_history) + 1)
        plt.semilogy(iterations, result.convergence_history, 'b-o', linewidth=2, markersize=6)
        plt.axhline(y=1e-4, color='r', linestyle='--', label='Tolerance (1e-4)')
        plt.xlabel('Iteration', fontsize=12)
        plt.ylabel('Relative Error', fontsize=12)
        plt.title('Convergence History', fontsize=14)
        plt.legend()
        plt.grid(True, alpha=0.3)
        
        # Plot 2: Temperature profile
        plt.subplot(1, 2, 2)
        distance = np.linspace(0, 0.01, len(result.temperature_profile)) * 1000
        plt.plot(distance, result.temperature_profile, 'b-', linewidth=2)
        plt.xlabel('Distance from back surface (mm)', fontsize=12)
        plt.ylabel('Temperature (°C)', fontsize=12)
        plt.title('Temperature Profile', fontsize=14)
        plt.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        results_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'results')
        os.makedirs(results_dir, exist_ok=True)
        output_path = os.path.join(results_dir, 'phase2_convergence_diagnostics.png')
        plt.savefig(output_path, dpi=150)
        print(f"\nDiagnostics plot saved to: {output_path}")
    
    return result

if __name__ == "__main__":
    test_phase2_diagnostics()