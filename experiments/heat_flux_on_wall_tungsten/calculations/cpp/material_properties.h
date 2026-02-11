#pragma once
#include <vector>
#include <string>
#include <cmath>

/**
 * @brief Material property evaluation using polynomial fits
 * 
 * Phase 4: Extended Properties
 * Supports temperature-dependent properties for fusion reactor materials:
 * - Thermal conductivity k(T)
 * - Specific heat capacity cp(T)
 * - Density ρ(T)
 * 
 * Properties are represented as polynomials: P(T) = sum(a_i * T^i)
 */
class MaterialProperties {
private:
    std::string material_name_;
    
    // Thermal conductivity
    std::vector<double> k_coeffs_;  // Thermal conductivity polynomial coefficients
    double k_constant_;             // Constant thermal conductivity (fallback)
    
    // Phase 4: Specific heat capacity
    std::vector<double> cp_coeffs_;  // Specific heat polynomial coefficients
    double cp_constant_;            // Constant specific heat (fallback)
    bool has_cp_;                   // Whether cp is defined
    
    // Phase 4: Density
    std::vector<double> rho_coeffs_;  // Density polynomial coefficients
    double rho_constant_;            // Constant density (fallback)
    bool has_rho_;                   // Whether rho is defined
    
    bool use_temp_dependent_;       // Enable/disable temperature dependence
    
    // Temperature range limits (Kelvin)
    double T_min_;
    double T_max_;
    
    /**
     * @brief Evaluate polynomial at temperature T
     * @param coeffs Polynomial coefficients [a0, a1, a2, ...] for a0 + a1*T + a2*T^2 + ...
     * @param T Temperature in Kelvin
     * @return Property value
     */
    double evaluate_polynomial(const std::vector<double>& coeffs, double T) const; 

public:
    /**
     * @brief Constructor with constant properties (backward compatible)
     * @param k Constant thermal conductivity (W/m·K)
     * @param material_name Material name
     */
    MaterialProperties(double k = 170.0, const std::string& material_name = "tungsten");
    
    /**
     * @brief Constructor with temperature-dependent properties
     * @param k_coeffs Polynomial coefficients for k(T) = a0 + a1*T + a2*T^2 + ...
     * @param T_min Minimum valid temperature (K)
     * @param T_max Maximum valid temperature (K)
     * @param material_name Material name
     */
    MaterialProperties(const std::vector<double>& k_coeffs, 
                      double T_min = 300.0, 
                      double T_max = 2500.0,
                      const std::string& material_name = "tungsten");
    
    /**
     * @brief Constructor with extended properties (Phase 4)
     * @param k_coeffs Thermal conductivity polynomial coefficients
     * @param cp_coeffs Specific heat capacity polynomial coefficients (optional)
     * @param rho_coeffs Density polynomial coefficients (optional)
     * @param T_min Minimum valid temperature (K)
     * @param T_max Maximum valid temperature (K)
     * @param material_name Material name
     */
    MaterialProperties(const std::vector<double>& k_coeffs,
                      const std::vector<double>& cp_coeffs,
                      const std::vector<double>& rho_coeffs,
                      double T_min = 300.0,
                      double T_max = 2500.0,
                      const std::string& material_name = "tungsten");
    
    /**
     * @brief Get thermal conductivity at temperature T
     * @param T Temperature in Kelvin
     * @return Thermal conductivity in W/m·K
     */
    double thermal_conductivity(double T) const;
    
    /**
     * @brief Get thermal conductivity at temperature T (Celsius input)
     * @param T_C Temperature in Celsius
     * @return Thermal conductivity in W/m·K
     */
    double thermal_conductivity_celsius(double T_C) const;
    
    /**
     * @brief Get specific heat capacity at temperature T (Phase 4)
     * @param T Temperature in Kelvin
     * @return Specific heat capacity in J/kg·K
     */
    double specific_heat(double T) const;
    
    /**
     * @brief Get specific heat capacity at temperature T (Celsius input) (Phase 4)
     * @param T_C Temperature in Celsius
     * @return Specific heat capacity in J/kg·K
     */
    double specific_heat_celsius(double T_C) const;
    
    /**
     * @brief Get density at temperature T (Phase 4)
     * @param T Temperature in Kelvin
     * @return Density in kg/m³
     */
    double density(double T) const;
    
    /**
     * @brief Get density at temperature T (Celsius input) (Phase 4)
     * @param T_C Temperature in Celsius
     * @return Density in kg/m³
     */
    double density_celsius(double T_C) const;
    
    /**
     * @brief Check if specific heat capacity is defined (Phase 4)
     */
    bool has_specific_heat() const { return has_cp_; }
    
    /**
     * @brief Check if density is defined (Phase 4)
     */
    bool has_density() const { return has_rho_; }
    
    /**
     * @brief Get thermal diffusivity α = k / (ρ * cp) (Phase 4)
     * @param T Temperature in Kelvin
     * @return Thermal diffusivity in m²/s
     */
    double thermal_diffusivity(double T) const;
    
    /**
     * @brief Get thermal diffusivity at temperature T (Celsius input) (Phase 4)
     * @param T_C Temperature in Celsius
     * @return Thermal diffusivity in m²/s
     */
    double thermal_diffusivity_celsius(double T_C) const;
    
    /**
     * @brief Enable or disable temperature-dependent properties
     * @param enable True to enable, false to use constant value
     */
    void set_temperature_dependent(bool enable);
    
    /**
     * @brief Check if temperature-dependent properties are enabled
     */
    bool is_temperature_dependent() const { return use_temp_dependent_; }
    
    /**
     * @brief Get material name
     */
    std::string get_material_name() const { return material_name_; }
    
    /**
     * @brief Get constant thermal conductivity (fallback value)
     */
    double get_constant_conductivity() const { return k_constant_; }
    
    /**
     * @brief Get constant specific heat capacity (Phase 4)
     */
    double get_constant_specific_heat() const { return cp_constant_; }
    
    /**
     * @brief Get constant density (Phase 4)
     */
    double get_constant_density() const { return rho_constant_; }
    
    /**
     * @brief Clamp temperature to valid range
     * @param T Temperature in Kelvin
     * @return Clamped temperature
     */
    double clamp_temperature(double T) const;
    
    /**
     * @brief Get minimum valid temperature (Kelvin)
     */
    double get_min_temperature() const { return T_min_; }
    
    /**
     * @brief Get maximum valid temperature (Kelvin)
     */
    double get_max_temperature() const { return T_max_; }
    
    /**
     * @brief Validate temperature is within valid range
     * @param T Temperature in Kelvin
     * @return True if temperature is within valid range
     */
    bool is_temperature_valid(double T) const {
        return (T >= T_min_ && T <= T_max_);
    }
    
    /**
     * @brief Get temperature range warning if outside valid range
     * @param T Temperature in Kelvin
     * @return Warning message if outside range, empty string if valid
     */
    std::string get_temperature_warning(double T) const {
        if (T < T_min_) {
            return "Temperature below valid range: " + std::to_string(T) + " K < " + std::to_string(T_min_) + " K";
        }
        if (T > T_max_) {
            return "Temperature above valid range: " + std::to_string(T) + " K > " + std::to_string(T_max_) + " K";
        }
        return "";
    }

    /**
     * @brief Create default tungsten material properties
     * Based on typical tungsten thermal conductivity data:
     * k(T) ≈ 173.0 - 0.032*T + 1.2e-5*T² - 2.0e-9*T³ [W/m·K]
     * Valid range: 300K to 2500K
     */
    static MaterialProperties tungsten();
};