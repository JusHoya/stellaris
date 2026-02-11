#include "material_properties.h"
#include <algorithm>
#include <stdexcept>

MaterialProperties::MaterialProperties(double k, const std::string& material_name)
    : material_name_(material_name),
      k_constant_(k),
      cp_constant_(130.0),  // Default tungsten cp
      rho_constant_(19300.0),  // Default tungsten density
      has_cp_(false),
      has_rho_(false),
      use_temp_dependent_(false),
      T_min_(300.0),
      T_max_(2500.0) {
    // Initialize with constant values
    k_coeffs_ = {k};
    cp_coeffs_ = {cp_constant_};
    rho_coeffs_ = {rho_constant_};
}

MaterialProperties::MaterialProperties(const std::vector<double>& k_coeffs,
                                     double T_min,
                                     double T_max,
                                     const std::string& material_name)
    : material_name_(material_name),
      k_coeffs_(k_coeffs),
      k_constant_(k_coeffs.empty() ? 170.0 : k_coeffs[0]),
      cp_constant_(130.0),
      rho_constant_(19300.0),
      has_cp_(false),
      has_rho_(false),
      use_temp_dependent_(true),
      T_min_(T_min),
      T_max_(T_max) {
    if (k_coeffs.empty()) {
        throw std::invalid_argument("Polynomial coefficients cannot be empty");
    }
    cp_coeffs_ = {cp_constant_};
    rho_coeffs_ = {rho_constant_};
}

// Phase 4: Constructor with extended properties
MaterialProperties::MaterialProperties(const std::vector<double>& k_coeffs,
                                     const std::vector<double>& cp_coeffs,
                                     const std::vector<double>& rho_coeffs,
                                     double T_min,
                                     double T_max,
                                     const std::string& material_name)
    : material_name_(material_name),
      k_coeffs_(k_coeffs),
      k_constant_(k_coeffs.empty() ? 170.0 : k_coeffs[0]),
      cp_coeffs_(cp_coeffs),
      cp_constant_(cp_coeffs.empty() ? 130.0 : cp_coeffs[0]),
      rho_coeffs_(rho_coeffs),
      rho_constant_(rho_coeffs.empty() ? 19300.0 : rho_coeffs[0]),
      has_cp_(!cp_coeffs.empty()),
      has_rho_(!rho_coeffs.empty()),
      use_temp_dependent_(true),
      T_min_(T_min),
      T_max_(T_max) {
    if (k_coeffs.empty()) {
        throw std::invalid_argument("Thermal conductivity coefficients cannot be empty");
    }
}

double MaterialProperties::evaluate_polynomial(const std::vector<double>& coeffs, double T) const {
    if (coeffs.empty()) {
        return 0.0;
    }
    
    double result = 0.0;
    double T_power = 1.0;
    
    for (size_t i = 0; i < coeffs.size(); ++i) {
        result += coeffs[i] * T_power;
        T_power *= T;
    }
    
    return result;
}

double MaterialProperties::thermal_conductivity(double T) const {
    // Clamp temperature to valid range
    T = clamp_temperature(T);
    
    if (!use_temp_dependent_ || k_coeffs_.size() == 1) {
        return k_constant_;
    }
    
    return evaluate_polynomial(k_coeffs_, T);
}

double MaterialProperties::thermal_conductivity_celsius(double T_C) const {
    double T_K = T_C + 273.15;
    return thermal_conductivity(T_K);
}

double MaterialProperties::specific_heat(double T) const {
    T = clamp_temperature(T);
    
    if (!has_cp_) {
        return cp_constant_;
    }
    
    if (!use_temp_dependent_ || cp_coeffs_.size() == 1) {
        return cp_constant_;
    }
    
    return evaluate_polynomial(cp_coeffs_, T);
}

double MaterialProperties::specific_heat_celsius(double T_C) const {
    double T_K = T_C + 273.15;
    return specific_heat(T_K);
}

double MaterialProperties::density(double T) const {
    T = clamp_temperature(T);
    
    if (!has_rho_) {
        return rho_constant_;
    }
    
    if (!use_temp_dependent_ || rho_coeffs_.size() == 1) {
        return rho_constant_;
    }
    
    return evaluate_polynomial(rho_coeffs_, T);
}

double MaterialProperties::density_celsius(double T_C) const {
    double T_K = T_C + 273.15;
    return density(T_K);
}

double MaterialProperties::thermal_diffusivity(double T) const {
    double k = thermal_conductivity(T);
    double rho = density(T);
    double cp = specific_heat(T);
    
    if (rho <= 0.0 || cp <= 0.0) {
        return 0.0;  // Invalid
    }
    
    return k / (rho * cp);  // α = k / (ρ * cp)
}

double MaterialProperties::thermal_diffusivity_celsius(double T_C) const {
    double T_K = T_C + 273.15;
    return thermal_diffusivity(T_K);
}

void MaterialProperties::set_temperature_dependent(bool enable) {
    use_temp_dependent_ = enable && (k_coeffs_.size() > 1);
}

double MaterialProperties::clamp_temperature(double T) const {
    return std::max(T_min_, std::min(T_max_, T));
}

MaterialProperties MaterialProperties::tungsten() {
    // Tungsten thermal conductivity polynomial fit
    // Based on typical data: k decreases from ~170 W/m·K at 300K to ~100 W/m·K at 2000K
    // k(T) = 173.0 - 0.032*T + 1.2e-5*T² - 2.0e-9*T³ [W/m·K]
    // where T is in Kelvin
    std::vector<double> k_coeffs = {
        173.0,           // a0
        -0.032,          // a1
        1.2e-5,          // a2
        -2.0e-9          // a3
    };
    
    return MaterialProperties(k_coeffs, 300.0, 2500.0, "tungsten");
}