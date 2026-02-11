#include "thermal_analysis.h"
#include <algorithm>
#include <iomanip>
#include <sstream>
#include <cmath>
#include <functional>

// Constructor with constant properties (backward compatible)
ThermalAnalyzer::ThermalAnalyzer(double k, double h, double thickness)
    : material_(k), h_(h), thickness_(thickness), 
      use_temp_dependent_(false), max_iterations_(20), convergence_tolerance_(1e-4),
      store_convergence_history_(false), use_adaptive_iteration_(false) {
}

// Constructor with material properties
ThermalAnalyzer::ThermalAnalyzer(const MaterialProperties& material, 
                                 double h, 
                                 double thickness,
                                 bool use_temp_dependent)
    : material_(material), h_(h), thickness_(thickness),
      use_temp_dependent_(use_temp_dependent && material.is_temperature_dependent()),
      max_iterations_(20), convergence_tolerance_(1e-4),
      store_convergence_history_(false), use_adaptive_iteration_(true) {  // Adaptive iteration enabled by default
}



ThermalResult ThermalAnalyzer::analyze(double heat_flux, double coolant_temp) {
    ThermalResult result;
    
    if (use_temp_dependent_) {
        // Use iterative solver for temperature-dependent properties
        ThermalAnalyzer::IterativeSolverResult solver_result = solve_iterative(heat_flux, coolant_temp, 100);
        result.temperature_profile = solver_result.profile;
        result.iterations = solver_result.iterations;
        result.converged = solver_result.converged;
        result.final_error = solver_result.final_error;  // Phase 2
        result.convergence_history = solver_result.convergence_history;  // Phase 2
        
        // Extract key temperatures from profile
        result.back_surface_temp = solver_result.profile[0];
        result.max_temperature = solver_result.profile.back();
        result.temperature_drop = result.max_temperature - result.back_surface_temp;
    } else {
        // Original constant property calculation
        double k = material_.get_constant_conductivity();
        
        result.temperature_drop = (heat_flux * thickness_) / k;
        result.back_surface_temp = coolant_temp + (heat_flux / h_);
        result.max_temperature = result.back_surface_temp + result.temperature_drop;
        result.temperature_profile = compute_profile(heat_flux, coolant_temp);
        result.iterations = 1;
        result.converged = true;
        result.final_error = 0.0;
    }
    
    return result;
}

bool ThermalAnalyzer::check_convergence(const std::vector<double>& T_old, 
                                        const std::vector<double>& T_new,
                                        double& max_abs_error,
                                        double& max_rel_error,
                                        double& avg_error) const {
    if (T_old.size() != T_new.size()) {
        return false;
    }
    
    max_abs_error = 0.0;
    max_rel_error = 0.0;
    double sum_error = 0.0;
    
    for (size_t i = 0; i < T_old.size(); ++i) {
        double abs_error = std::abs(T_new[i] - T_old[i]);
        max_abs_error = std::max(max_abs_error, abs_error);
        sum_error += abs_error;
        
        // Relative error (avoid division by zero)
        if (std::abs(T_old[i]) > 1.0) {
            double rel_error = abs_error / std::abs(T_old[i]);
            max_rel_error = std::max(max_rel_error, rel_error);
        } else {
            // For very small temperatures, use absolute error normalized by 100K
            double rel_error = abs_error / 100.0;
            max_rel_error = std::max(max_rel_error, rel_error);
        }
    }
    
    avg_error = sum_error / T_old.size();
    
    // Converged if both absolute and relative errors are below tolerance
    // Use stricter criteria: both must pass
    double abs_tolerance = 1.0;  // 1°C absolute tolerance
    return (max_abs_error < abs_tolerance) && (max_rel_error < convergence_tolerance_);
}

std::vector<double> ThermalAnalyzer::apply_adaptive_refinement(const std::vector<double>& T_current,
                                                               double heat_flux,
                                                               int n_points,
                                                               double dx) {
    std::vector<double> T_refined = T_current;
    
    // Identify high-gradient region (last 30% of wall, near plasma surface)
    int refinement_start = static_cast<int>(0.7 * n_points);
    
    // Apply sub-iterations in high-gradient region
    for (int sub_iter = 0; sub_iter < 3; ++sub_iter) {
        for (int i = refinement_start; i < n_points; ++i) {
            if (i == 0) continue;
            
            double T_prev_K = T_refined[i-1] + 273.15;
            double k_prev = material_.thermal_conductivity(T_prev_K);
            
            // Predict and refine
            double T_pred_K = T_refined[i-1] + 273.15 + (heat_flux * dx) / k_prev;
            double k_pred = material_.thermal_conductivity(T_pred_K);
            double k_avg = (k_prev + k_pred) / 2.0;
            
            // Update temperature
            double T_new = T_refined[i-1] + (heat_flux * dx) / k_avg;
            T_refined[i] = 0.7 * T_refined[i] + 0.3 * T_new;  // Weighted update for stability
        }
    }
    
    return T_refined;
}

ThermalAnalyzer::IterativeSolverResult ThermalAnalyzer::solve_iterative(double heat_flux, double coolant_temp, int n_points) {
    ThermalAnalyzer::IterativeSolverResult result;
    result.iterations = 0;
    result.converged = false;
    result.final_error = 0.0;
    
    std::vector<double> T_old(n_points);
    std::vector<double> T_new(n_points);
    
    double dx = thickness_ / (n_points - 1);
    double T_coolant_K = coolant_temp + 273.15;
    
    // Improved initial guess: linear profile with better estimate
    double k_avg = material_.thermal_conductivity(T_coolant_K + 500.0);
    double T_back_initial = T_coolant_K + (heat_flux / h_);
    double T_front_initial = T_back_initial + (heat_flux * thickness_) / k_avg;
    
    for (int i = 0; i < n_points; ++i) {
        double x_ratio = static_cast<double>(i) / (n_points - 1);
        T_old[i] = T_back_initial + x_ratio * (T_front_initial - T_back_initial);
    }
    
    // Phase 2: Enhanced iteration loop
    for (int iter = 0; iter < max_iterations_; ++iter) {
        result.iterations = iter + 1;
        
        // Calculate back surface temperature
        double T_back = T_coolant_K + (heat_flux / h_);
        T_new[0] = T_back;
        
        // Solve temperature profile from back to front
        for (int i = 1; i < n_points; ++i) {
            double T_prev_K = T_new[i-1];
            double k_prev = material_.thermal_conductivity(T_prev_K);
            
            // Predict temperature
            double T_pred_K = T_new[i-1] + (heat_flux * dx) / k_prev;
            
            // Refine using average k
            double k_pred = material_.thermal_conductivity(T_pred_K);
            double k_avg = (k_prev + k_pred) / 2.0;
            
            // Temperature at next point
            T_new[i] = T_new[i-1] + (heat_flux * dx) / k_avg;
        }
        
        // Phase 2: Apply adaptive refinement near plasma surface if enabled
        if (use_adaptive_iteration_ && iter > 2) {  // Start after a few iterations
            T_new = apply_adaptive_refinement(T_new, heat_flux, n_points, dx);
        }
        
        // Phase 2: Enhanced convergence check
        double max_abs_error, max_rel_error, avg_error;
        bool converged = check_convergence(T_old, T_new, max_abs_error, max_rel_error, avg_error);
        
        // Store convergence history if enabled
        if (store_convergence_history_) {
            result.convergence_history.push_back(max_rel_error);
        }
        
        // Swap arrays for next iteration
        T_old.swap(T_new);
        
        if (converged) {
            result.converged = true;
            result.final_error = max_rel_error;
            
            // Convert from Kelvin to Celsius
            for (double& T : T_old) {
                T = T - 273.15;
            }
            result.profile = T_old;
            return result;
        }
    }
    
    // Not converged - return best result
    result.final_error = result.convergence_history.empty() ? 1.0 : result.convergence_history.back();
    
    // Convert from Kelvin to Celsius
    for (double& T : T_old) {
        T = T - 273.15;
    }
    result.profile = T_old;
    return result;
}

std::vector<double> ThermalAnalyzer::compute_profile(double heat_flux, double coolant_temp, int n_points) {
    if (use_temp_dependent_) {
        ThermalAnalyzer::IterativeSolverResult solver_result = solve_iterative(heat_flux, coolant_temp, n_points);
        return solver_result.profile;
    }
    
    // Original constant property calculation
    std::vector<double> profile;
    profile.reserve(n_points);
    
    double k = material_.get_constant_conductivity();
    double back_temp = coolant_temp + (heat_flux / h_);
    
    // Linear temperature gradient through wall (1D steady-state)
    for (int i = 0; i < n_points; ++i) {
        double x = static_cast<double>(i) / static_cast<double>(n_points - 1);  // 0 to 1
        double distance = x * thickness_;  // Distance from back surface
        
        // Temperature at distance x from back surface
        // T(x) = T_back - (q" * x) / k
        double temp = back_temp - (heat_flux * distance) / k;
        profile.push_back(temp);
    }
    
    return profile;
}

void ThermalAnalyzer::save_results(const ThermalResult& result, const std::string& filename) {
    std::ofstream file(filename);
    if (!file.is_open()) {
        throw std::runtime_error("Cannot open file: " + filename);
    }
    
    // Write header
    file << "Parameter,Value,Unit\n";
    file << "Max Temperature," << std::fixed << std::setprecision(2) 
         << result.max_temperature << ",°C\n";
    file << "Back Surface Temperature," << result.back_surface_temp << ",°C\n";
    file << "Temperature Drop," << result.temperature_drop << ",°C\n";
    file << "Iterations," << result.iterations << ",\n";
    file << "Converged," << (result.converged ? "Yes" : "No") << ",\n";
    file << "Final Error," << std::scientific << std::setprecision(6) 
         << result.final_error << ",relative\n";
    
    // Phase 2: Write convergence history if available
    if (!result.convergence_history.empty()) {
        file << "\nConvergence History (Iteration, Relative Error)\n";
        file << "Iteration,Relative Error\n";
        for (size_t i = 0; i < result.convergence_history.size(); ++i) {
            file << (i + 1) << "," << std::scientific << std::setprecision(6) 
                 << result.convergence_history[i] << "\n";
        }
    }
    
    // Write temperature profile
    file << "\nTemperature Profile (Distance from back surface, Temperature)\n";
    file << "Distance (m),Temperature (°C)\n";
    
    for (size_t i = 0; i < result.temperature_profile.size(); ++i) {
        double distance = static_cast<double>(i) / static_cast<double>(result.temperature_profile.size() - 1) * thickness_;
        file << std::fixed << std::setprecision(6) << distance << "," 
             << std::setprecision(2) << result.temperature_profile[i] << "\n";
    }
    
    file.close();
}

double ThermalAnalyzer::get_thermal_conductivity() const {
    if (use_temp_dependent_) {
        // Return conductivity at a reference temperature (e.g., 1000°C)
        return material_.thermal_conductivity_celsius(1000.0);
    }
    return material_.get_constant_conductivity();
}

double ThermalAnalyzer::get_thermal_conductivity_at_temp(double T_C) const {
    return material_.thermal_conductivity_celsius(T_C);
}

void ThermalAnalyzer::set_temperature_dependent(bool enable) {
    use_temp_dependent_ = enable && material_.is_temperature_dependent();
}

double ThermalAnalyzer::calculate_stable_timestep(double dx, const std::vector<double>& T_profile) const {
    // Find maximum thermal diffusivity in current temperature profile
    double alpha_max = 0.0;
    
    for (double T_K : T_profile) {
        double alpha = material_.thermal_diffusivity(T_K);
        if (alpha > alpha_max) {
            alpha_max = alpha;
        }
    }
    
    // If material doesn't have cp/rho, use a conservative estimate
    if (alpha_max <= 0.0) {
        // Fallback: estimate from constant properties
        double k = material_.get_constant_conductivity();
        double rho = material_.has_density() ? material_.get_constant_density() : 19300.0;
        double cp = material_.has_specific_heat() ? material_.get_constant_specific_heat() : 130.0;
        alpha_max = k / (rho * cp);
    }
    
    // CFL condition for stability: dt < 0.5 * dx² / α
    // Use safety factor of 0.4 for stability
    double dt_stable = 0.4 * dx * dx / alpha_max;
    
    return dt_stable;
}

std::vector<double> ThermalAnalyzer::solve_timestep_explicit(
    const std::vector<double>& T_old,
    double heat_flux,
    double coolant_temp,
    double dt,
    double dx) {
    
    int n = static_cast<int>(T_old.size());
    std::vector<double> T_new(n);
    
    // Boundary condition at back surface (coolant interface)
    // Energy balance: -k * dT/dx = h * (T_back - T_coolant)
    // Heat leaving by conduction = heat removed by convection
    double T_coolant_K = coolant_temp + 273.15;
    
    if (n > 1) {
        double T_interior = T_old[1];
        double k_avg = (material_.thermal_conductivity(T_old[0]) + 
                       material_.thermal_conductivity(T_interior)) / 2.0;
        
        // Energy balance: -k * (T_back - T_interior) / dx = h * (T_back - T_coolant)
        // Rearranging: T_back * (k/dx + h) = k/dx * T_interior + h * T_coolant
        double k_dx = k_avg / dx;
        T_new[0] = (k_dx * T_interior + h_ * T_coolant_K) / (k_dx + h_);
    } else {
        T_new[0] = T_coolant_K;  // If only one point, just use coolant temp
    }
    
    // Interior points: explicit finite difference
    // ρcp * ∂T/∂t = k * ∂²T/∂x²
    // T_new[i] = T_old[i] + (dt / (ρcp)) * (k * (T_old[i+1] - 2*T_old[i] + T_old[i-1]) / dx²)
    
    for (int i = 1; i < n - 1; ++i) {
        double T_i = T_old[i];
        double T_i_prev = T_old[i-1];
        double T_i_next = T_old[i+1];
        
        // Get material properties at current temperature
        double rho = material_.has_density() ? material_.density(T_i) : material_.get_constant_density();
        double cp = material_.has_specific_heat() ? material_.specific_heat(T_i) : material_.get_constant_specific_heat();
        double k = material_.thermal_conductivity(T_i);
        
        // Thermal diffusivity
        double alpha = k / (rho * cp);
        
        // Explicit finite difference: forward Euler
        double d2T_dx2 = (T_i_next - 2.0 * T_i + T_i_prev) / (dx * dx);
        T_new[i] = T_i + alpha * dt * d2T_dx2;
    }
    
    // Boundary condition at front surface (plasma-facing)
    // Blended approach: heat flux boundary for startup/operation, diffusion for shutdown
    if (n > 1) {
        int i = n - 1;
        double T_i = T_old[i];
        double T_i_prev = T_old[i-1];
        
        if (heat_flux > 1.0) {
            // STARTUP/OPERATION: Apply heat flux boundary condition
            // q" = -k * (T_front - T_prev) / dx
            // T_front = T_prev + (q" * dx) / k
            double T_i_prev_new = T_new[i-1];  // Use updated interior temperature
            double T_estimate = T_i_prev_new + (heat_flux * dx) / 170.0;  // Rough estimate
            double k = material_.thermal_conductivity(T_estimate);
            T_new[i] = T_i_prev_new + (heat_flux * dx) / k;
        } else {
            // SHUTDOWN: Zero heat flux (insulated) → dT/dx = 0 at front
            // Enforce zero-gradient strictly: T_front follows interior
            T_new[i] = T_new[i-1];
        }
        
        
        // Safety check
        if (T_new[i] < 0.0 || T_new[i] > 5000.0 || std::isnan(T_new[i])) {
            // Fallback to simple approach
            if (heat_flux > 1.0) {
                double k = material_.thermal_conductivity(T_i_prev);
                T_new[i] = T_i_prev + (heat_flux * dx) / k;
            } else {
                T_new[i] = T_new[i-1];  // Follow interior for shutdown
            }
        }
    }
    
    return T_new;
}

TransientResult ThermalAnalyzer::analyze_transient(
    const std::vector<double>& initial_temp,
    std::function<double(double)> heat_flux_func,
    std::function<double(double)> coolant_temp_func,
    double total_time,
    double dt,
    int n_spatial_points) {
    
    TransientResult result;
    result.final_time = total_time;
    
    // Convert initial temperature to Kelvin
    std::vector<double> T_current(n_spatial_points);
    if (initial_temp.size() == 1) {
        // Uniform initial temperature
        double T_init_K = initial_temp[0] + 273.15;
        std::fill(T_current.begin(), T_current.end(), T_init_K);
    } else if (initial_temp.size() == n_spatial_points) {
        // Provided profile
        for (int i = 0; i < n_spatial_points; ++i) {
            T_current[i] = initial_temp[i] + 273.15;
        }
    } else {
        throw std::invalid_argument("Initial temperature must be uniform (size 1) or match n_spatial_points");
    }
    
    double dx = thickness_ / (n_spatial_points - 1);
    
    // Calculate time step if not provided
    if (dt <= 0.0) {
        dt = calculate_stable_timestep(dx, T_current);
        // Use smaller time step for better accuracy and stability
        dt *= 0.5;

        // IMPORTANT: Do NOT increase dt beyond stability; accept more steps if needed
        // (Removed previous logic that raised dt to enforce a step cap)
    }
    
    // Time stepping
    double t = 0.0;
    int step = 0;
    const int save_interval = std::max(1, static_cast<int>(total_time / (dt * 1000.0)));  // Save ~1000 points
    
    while (t < total_time) {
        // Get current boundary conditions
        double heat_flux = heat_flux_func(t);
        double coolant_temp = coolant_temp_func(t);

        // Save current state for retry on instability
        std::vector<double> T_before = T_current;

        // Solve one time step
        T_current = solve_timestep_explicit(T_current, heat_flux, coolant_temp, dt, dx);

        // Validate and adapt dt if needed
        bool bad = false;
        for (double Tk : T_current) {
            if (std::isnan(Tk) || std::isinf(Tk) || Tk < 0.0) { bad = true; break; }
        }
        if (bad) {
            // Retry with smaller time step
            T_current = T_before;
            dt *= 0.5;
            continue;  // retry same time t
        }
        
        // Save results periodically
        if (step % save_interval == 0 || t + dt >= total_time) {
            result.time_points.push_back(t);
            
            // Convert to Celsius and store
            std::vector<double> T_profile_C(n_spatial_points);
            for (int i = 0; i < n_spatial_points; ++i) {
                T_profile_C[i] = T_current[i] - 273.15;
            }
            result.temperature_history.push_back(T_profile_C);
            result.max_temperature_history.push_back(T_profile_C.back());
            result.back_surface_temp_history.push_back(T_profile_C[0]);
        }
        
        t += dt;
        step++;
        
        // Safety check
        if (step > 1000000) {
            break;  // Prevent infinite loops
        }
    }
    
    result.time_steps = step;
    result.converged = (t >= total_time);
    
    return result;
}

TransientResult ThermalAnalyzer::analyze_startup(
    double initial_temp,
    double heat_flux,
    double coolant_temp,
    double total_time,
    double dt,
    int n_spatial_points) {
    
    // Create step function: heat flux ramps from 0 to final value
    auto heat_flux_func = [heat_flux, total_time](double t) -> double {
        // Linear ramp over first 10% of time, then constant
        double ramp_time = total_time * 0.1;
        if (t < ramp_time) {
            return heat_flux * (t / ramp_time);
        }
        return heat_flux;
    };
    
    auto coolant_temp_func = [coolant_temp](double t) -> double {
        return coolant_temp;
    };
    
    return analyze_transient(
        {initial_temp},
        heat_flux_func,
        coolant_temp_func,
        total_time,
        dt,
        n_spatial_points
    );
}

TransientResult ThermalAnalyzer::analyze_shutdown(
    double initial_temp,
    double coolant_temp,
    double total_time,
    double dt,
    int n_spatial_points) {
    
    // Heat flux goes to zero
    auto heat_flux_func = [](double t) -> double {
        return 0.0;
    };
    
    auto coolant_temp_func = [coolant_temp](double t) -> double {
        return coolant_temp;
    };
    
    return analyze_transient(
        {initial_temp},
        heat_flux_func,
        coolant_temp_func,
        total_time,
        dt,
        n_spatial_points
    );
}