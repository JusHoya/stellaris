#pragma once
#include <vector>
#include <string>
#include <cmath>

/**
 * @brief Coolant property evaluation using polynomial fits
 * 
 * Supports temperature-dependent properties for fusion reactor coolants:
 * - Thermal conductivity k(T)
 * - Specific heat capacity cp(T)
 * - Density ρ(T)
 * - Dynamic viscosity μ(T)
 * - Prandtl number Pr(T)
 * 
 * Properties are represented as polynomials: P(T) = sum(a_i * T^i)
 */
class CoolantProperties {
private:
    std::string coolant_name_;
    
    // Thermal conductivity
    std::vector<double> k_coeffs_;
    double k_constant_;
    
    // Specific heat capacity
    std::vector<double> cp_coeffs_;
    double cp_constant_;
    bool has_cp_;
    
    // Density
    std::vector<double> rho_coeffs_;
    double rho_constant_;
    bool has_rho_;
    
    // Dynamic viscosity
    std::vector<double> mu_coeffs_;
    double mu_constant_;
    bool has_mu_;
    
    // Prandtl number
    std::vector<double> pr_coeffs_;
    double pr_constant_;
    bool has_pr_;
    
    bool use_temp_dependent_;
    
    // Temperature range limits (Kelvin)
    double T_min_;
    double T_max_;
    
    /**
     * @brief Evaluate polynomial at temperature T
     */
    double evaluate_polynomial(const std::vector<double>& coeffs, double T) const;
    
    /**
     * @brief Clamp temperature to valid range
     */
    double clamp_temperature(double T) const;

public:
    /**
     * @brief Constructor with constant properties
     */
    CoolantProperties(double k = 0.15, double cp = 5193.0, double rho = 3.5,
                     double mu = 2.0e-5, double pr = 0.66,
                     const std::string& coolant_name = "helium");
    
    /**
     * @brief Constructor with temperature-dependent properties
     */
    CoolantProperties(const std::vector<double>& k_coeffs,
                     const std::vector<double>& cp_coeffs,
                     const std::vector<double>& rho_coeffs,
                     const std::vector<double>& mu_coeffs,
                     const std::vector<double>& pr_coeffs,
                     double T_min = 300.0,
                     double T_max = 1000.0,
                     const std::string& coolant_name = "helium");
    
    // Thermal conductivity
    double thermal_conductivity(double T) const;  // Kelvin
    double thermal_conductivity_celsius(double T_C) const { return thermal_conductivity(T_C + 273.15); }

    // Specific heat capacity
    double specific_heat(double T) const;  // Kelvin
    double specific_heat_celsius(double T_C) const { return specific_heat(T_C + 273.15); }

    // Density
    double density(double T) const;  // Kelvin
    double density_celsius(double T_C) const { return density(T_C + 273.15); }

    // Dynamic viscosity
    double viscosity(double T) const;  // Kelvin
    double viscosity_celsius(double T_C) const { return viscosity(T_C + 273.15); }

    // Prandtl number
    double prandtl_number(double T) const;  // Kelvin
    double prandtl_number_celsius(double T_C) const { return prandtl_number(T_C + 273.15); }
    
    // Getters
    std::string get_coolant_name() const { return coolant_name_; }
    double get_constant_conductivity() const { return k_constant_; }
    double get_constant_specific_heat() const { return cp_constant_; }
    double get_constant_density() const { return rho_constant_; }
    double get_constant_viscosity() const { return mu_constant_; }
    double get_constant_prandtl() const { return pr_constant_; }
    double get_min_temperature() const { return T_min_; }
    double get_max_temperature() const { return T_max_; }
    bool is_temperature_dependent() const { return use_temp_dependent_; }
    bool has_specific_heat() const { return has_cp_; }
    bool has_density() const { return has_rho_; }
    bool has_viscosity() const { return has_mu_; }
    bool has_prandtl() const { return has_pr_; }
    
    void set_temperature_dependent(bool enable);
    bool is_temperature_valid(double T) const;
    
    // Static factory methods for common coolants
    static CoolantProperties helium();
    static CoolantProperties water();
    static CoolantProperties liquid_metal();  // e.g., Li-Pb
};