#pragma once
#include <vector>
#include <string>
#include <fstream>
#include <cmath>
#include <functional>
#include "material_properties.h"

/**
 * @brief Structure to hold thermal analysis results
 */
struct ThermalResult {
    double max_temperature;           // Maximum temperature (plasma-facing surface)
    double back_surface_temp;         // Temperature at coolant interface
    double temperature_drop;          // Temperature drop across wall
    std::vector<double> temperature_profile;  // Temperature profile through wall
    int iterations;                    // Number of iterations (for iterative solver)
    bool converged;                    // Convergence status
    double final_error;                // Final convergence error (Phase 2)
    std::vector<double> convergence_history;  // Convergence error per iteration (Phase 2)
    
    ThermalResult() : max_temperature(0.0), back_surface_temp(0.0), 
                     temperature_drop(0.0), iterations(0), converged(false),
                     final_error(0.0) {}
};

/**
 * @brief Structure to hold transient thermal analysis results
 */
 struct TransientResult {
    std::vector<double> time_points;              // Time points (seconds)
    std::vector<std::vector<double>> temperature_history;  // Temperature profiles at each time step
    std::vector<double> max_temperature_history;  // Maximum temperature vs time
    std::vector<double> back_surface_temp_history;  // Back surface temperature vs time
    double final_time;                            // Final simulation time
    int time_steps;                               // Number of time steps
    bool converged;                               // Whether simulation completed successfully
    
    TransientResult() : final_time(0.0), time_steps(0), converged(false) {}
};

/**
 * @brief Thermal analyzer class for fusion reactor first wall calculations
 */
class ThermalAnalyzer {
private:
    MaterialProperties material_;
    double h_;
    double thickness_;
    bool use_temp_dependent_;
    int max_iterations_;
    double convergence_tolerance_;
    bool store_convergence_history_;  // Phase 2: Enable convergence history storage
    bool use_adaptive_iteration_;     // Phase 2: Enable adaptive iteration near plasma surface

    /**
     * @brief Structure to hold iterative solver results
     */
    struct IterativeSolverResult {
        std::vector<double> profile;
        int iterations;
        bool converged;
        double final_error;                    // Phase 2: Final convergence error
        std::vector<double> convergence_history;  // Phase 2: Error history
    };

    /**
     * @brief Solve temperature profile iteratively (for temperature-dependent properties)
     * @param heat_flux Heat flux in W/m²
     * @param coolant_temp Coolant temperature in °C
     * @param n_points Number of points in profile
     * @return IterativeSolverResult with profile, iterations, and convergence status
     */
    IterativeSolverResult solve_iterative(double heat_flux, double coolant_temp, int n_points);

    /**
     * @brief Enhanced convergence check with multiple criteria (Phase 2)
     * @param T_old Previous iteration temperatures
     * @param T_new Current iteration temperatures
     * @param max_abs_error Output: maximum absolute error
     * @param max_rel_error Output: maximum relative error
     * @param avg_error Output: average error
     * @return True if converged according to all criteria
     */
    bool check_convergence(const std::vector<double>& T_old, 
                          const std::vector<double>& T_new,
                          double& max_abs_error,
                          double& max_rel_error,
                          double& avg_error) const;

    /**
     * @brief Apply adaptive iteration near plasma surface (Phase 2)
     * Refines solution in high-temperature gradient regions
     * @param T_current Current temperature profile
     * @param heat_flux Heat flux in W/m²
     * @param n_points Number of points
     * @param dx Spatial step size
     * @return Refined temperature profile
     */
    std::vector<double> apply_adaptive_refinement(const std::vector<double>& T_current,
                                                   double heat_flux,
                                                   int n_points,
                                                   double dx);

public:
    /**
     * @brief Constructor with constant properties (backward compatible)
     * @param k Thermal conductivity in W/m·K
     * @param h Heat transfer coefficient in W/m²·K
     * @param thickness Wall thickness in meters
     */
    ThermalAnalyzer(double k = 170.0, double h = 7000.0, double thickness = 0.01);
    
    /**
     * @brief Constructor with material properties object
     * @param material MaterialProperties object
     * @param h Heat transfer coefficient in W/m²·K
     * @param thickness Wall thickness in meters
     * @param use_temp_dependent Enable temperature-dependent properties
     */
    ThermalAnalyzer(const MaterialProperties& material, 
                   double h = 7000.0, 
                   double thickness = 0.01,
                   bool use_temp_dependent = true);
    
    /**
     * @brief Perform thermal analysis
     * @param heat_flux Heat flux in W/m²
     * @param coolant_temp Coolant temperature in °C
     * @return ThermalResult containing all calculated values
     */
    ThermalResult analyze(double heat_flux, double coolant_temp);
    
    /**
     * @brief Compute temperature profile through wall
     * @param heat_flux Heat flux in W/m²
     * @param coolant_temp Coolant temperature in °C
     * @param n_points Number of points in profile
     * @return Vector of temperatures at each point
     */
    std::vector<double> compute_profile(double heat_flux, double coolant_temp, int n_points = 100);
    
    /**
     * @brief Save results to CSV file
     * @param result ThermalResult to save
     * @param filename Output filename
     */
    void save_results(const ThermalResult& result, const std::string& filename);
    
    /**
     * @brief Perform transient thermal analysis (startup/shutdown)
     * @param initial_temp Initial temperature profile (°C) or uniform initial temperature
     * @param heat_flux_func Function returning heat flux at time t (W/m²)
     * @param coolant_temp_func Function returning coolant temperature at time t (°C)
     * @param total_time Total simulation time (seconds)
     * @param dt Time step (seconds), if <= 0, will be auto-calculated
     * @param n_spatial_points Number of spatial points in wall
     * @return TransientResult containing temperature history
     */
     TransientResult analyze_transient(
        const std::vector<double>& initial_temp,
        std::function<double(double)> heat_flux_func,
        std::function<double(double)> coolant_temp_func,
        double total_time,
        double dt = 0.0,
        int n_spatial_points = 100
    );
    
    /**
     * @brief Perform transient analysis with constant boundary conditions
     * Convenience method for startup/shutdown with step changes
     * @param initial_temp Initial uniform temperature (°C)
     * @param heat_flux Final heat flux (W/m²)
     * @param coolant_temp Coolant temperature (°C)
     * @param total_time Total simulation time (seconds)
     * @param dt Time step (seconds), if <= 0, will be auto-calculated
     * @param n_spatial_points Number of spatial points
     * @return TransientResult containing temperature history
     */
    TransientResult analyze_startup(
        double initial_temp,
        double heat_flux,
        double coolant_temp,
        double total_time,
        double dt = 0.0,
        int n_spatial_points = 100
    );
    
    /**
     * @brief Perform shutdown analysis (heat flux goes to zero)
     * @param initial_temp Initial uniform temperature (°C)
     * @param coolant_temp Coolant temperature (°C)
     * @param total_time Total simulation time (seconds)
     * @param dt Time step (seconds), if <= 0, will be auto-calculated
     * @param n_spatial_points Number of spatial points
     * @return TransientResult containing temperature history
     */
    TransientResult analyze_shutdown(
        double initial_temp,
        double coolant_temp,
        double total_time,
        double dt = 0.0,
        int n_spatial_points = 100
    );

    // Getters - MOVE THESE TO PUBLIC SECTION
    double get_thermal_conductivity() const;
    double get_thermal_conductivity_at_temp(double T_C) const;
    double get_heat_transfer_coefficient() const { return h_; }
    double get_thickness() const { return thickness_; }
    MaterialProperties get_material_properties() const { return material_; }
    bool is_temperature_dependent() const { return use_temp_dependent_; }
    
    // Setters - MOVE THESE TO PUBLIC SECTION
    void set_temperature_dependent(bool enable);
    void set_heat_transfer_coefficient(double h) { h_ = h; }
    void set_max_iterations(int max_iter) { max_iterations_ = max_iter; }
    void set_convergence_tolerance(double tolerance) { convergence_tolerance_ = tolerance; }
    
    // Phase 2: Enhanced solver settings - MOVE THESE TO PUBLIC SECTION
    void set_store_convergence_history(bool enable) { store_convergence_history_ = enable; }
    void set_adaptive_iteration(bool enable) { use_adaptive_iteration_ = enable; }
    bool get_store_convergence_history() const { return store_convergence_history_; }
    bool get_adaptive_iteration() const { return use_adaptive_iteration_; }

private:
    /**
     * @brief Calculate stable time step for explicit method
     * Uses CFL condition: dt < 0.5 * dx² / α_max
     * @param dx Spatial step size
     * @param T_profile Current temperature profile (Kelvin)
     * @return Stable time step (seconds)
     */
    double calculate_stable_timestep(double dx, const std::vector<double>& T_profile) const;
    
    /**
     * @brief Solve one time step using explicit finite difference
     * @param T_old Temperature profile at previous time (Kelvin)
     * @param heat_flux Current heat flux (W/m²)
     * @param coolant_temp Current coolant temperature (Kelvin)
     * @param dt Time step (seconds)
     * @param dx Spatial step size (meters)
     * @return New temperature profile (Kelvin)
     */
    std::vector<double> solve_timestep_explicit(
        const std::vector<double>& T_old,
        double heat_flux,
        double coolant_temp,
        double dt,
        double dx
    );
};