#include "coolant_properties.h"
#include <algorithm>

CoolantProperties::CoolantProperties(double k, double cp, double rho, double mu, double pr,
                                     const std::string& coolant_name)
    : coolant_name_(coolant_name),
      k_coeffs_({k}), k_constant_(k),
      cp_coeffs_({cp}), cp_constant_(cp), has_cp_(true),
      rho_coeffs_({rho}), rho_constant_(rho), has_rho_(true),
      mu_coeffs_({mu}), mu_constant_(mu), has_mu_(true),
      pr_coeffs_({pr}), pr_constant_(pr), has_pr_(true),
      use_temp_dependent_(false),
      T_min_(300.0), T_max_(1000.0) {
}

CoolantProperties::CoolantProperties(const std::vector<double>& k_coeffs,
                                     const std::vector<double>& cp_coeffs,
                                     const std::vector<double>& rho_coeffs,
                                     const std::vector<double>& mu_coeffs,
                                     const std::vector<double>& pr_coeffs,
                                     double T_min, double T_max,
                                     const std::string& coolant_name)
    : coolant_name_(coolant_name),
      k_coeffs_(k_coeffs), k_constant_(k_coeffs.empty() ? 0.15 : k_coeffs[0]),
      cp_coeffs_(cp_coeffs), cp_constant_(cp_coeffs.empty() ? 5193.0 : cp_coeffs[0]), has_cp_(!cp_coeffs.empty()),
      rho_coeffs_(rho_coeffs), rho_constant_(rho_coeffs.empty() ? 3.5 : rho_coeffs[0]), has_rho_(!rho_coeffs.empty()),
      mu_coeffs_(mu_coeffs), mu_constant_(mu_coeffs.empty() ? 2.0e-5 : mu_coeffs[0]), has_mu_(!mu_coeffs.empty()),
      pr_coeffs_(pr_coeffs), pr_constant_(pr_coeffs.empty() ? 0.66 : pr_coeffs[0]), has_pr_(!pr_coeffs.empty()),
      use_temp_dependent_(true),
      T_min_(T_min), T_max_(T_max) {
}

double CoolantProperties::evaluate_polynomial(const std::vector<double>& coeffs, double T) const {
    if (coeffs.empty()) return 0.0;
    if (coeffs.size() == 1) return coeffs[0];
    
    double result = 0.0;
    double T_power = 1.0;
    for (double coeff : coeffs) {
        result += coeff * T_power;
        T_power *= T;
    }
    return result;
}

double CoolantProperties::clamp_temperature(double T) const {
    return std::max(T_min_, std::min(T_max_, T));
}

double CoolantProperties::thermal_conductivity(double T) const {
    T = clamp_temperature(T);
    if (!use_temp_dependent_ || k_coeffs_.size() == 1) {
        return k_constant_;
    }
    return evaluate_polynomial(k_coeffs_, T);
}


double CoolantProperties::specific_heat(double T) const {
    T = clamp_temperature(T);
    if (!has_cp_) return cp_constant_;
    if (!use_temp_dependent_ || cp_coeffs_.size() == 1) {
        return cp_constant_;
    }
    return evaluate_polynomial(cp_coeffs_, T);
}

double CoolantProperties::density(double T) const {
    T = clamp_temperature(T);
    double rho = rho_constant_;
    if (has_rho_) {
        if (!use_temp_dependent_ || rho_coeffs_.size() == 1) {
            rho = rho_constant_;
        } else {
            rho = evaluate_polynomial(rho_coeffs_, T);
        }
    }
    // Clamp to positive to avoid non-physical values
    if (rho <= 0.0) rho = std::max(1e-6, rho_constant_);
    return rho;
}

double CoolantProperties::viscosity(double T) const {
    T = clamp_temperature(T);
    double mu = mu_constant_;
    if (has_mu_) {
        if (!use_temp_dependent_ || mu_coeffs_.size() == 1) {
            mu = mu_constant_;
        } else {
            mu = evaluate_polynomial(mu_coeffs_, T);
        }
    }
    if (mu <= 0.0) mu = std::max(1e-9, mu_constant_);
    return mu;
}

double CoolantProperties::prandtl_number(double T) const {
    T = clamp_temperature(T);
    double pr = pr_constant_;
    if (has_pr_) {
        if (!use_temp_dependent_ || pr_coeffs_.size() == 1) {
            pr = pr_constant_;
        } else {
            pr = evaluate_polynomial(pr_coeffs_, T);
        }
    }
    if (pr <= 0.0) pr = std::max(1e-6, pr_constant_);
    return pr;
}

void CoolantProperties::set_temperature_dependent(bool enable) {
    use_temp_dependent_ = enable && (k_coeffs_.size() > 1 || cp_coeffs_.size() > 1);
}

bool CoolantProperties::is_temperature_valid(double T) const {
    return (T >= T_min_ && T <= T_max_);
}

// Static factory methods
CoolantProperties CoolantProperties::helium() {
    // Helium at ~8 MPa in 300–1000 K; use safe constant properties to avoid non-physical fits
    // Typical ranges: k ≈ 0.2–0.3 W/m·K, cp ≈ 5.2 kJ/kg·K, ρ ≈ 7–13 kg/m³, μ ≈ 2–4e-5 Pa·s, Pr ≈ 0.7
    return CoolantProperties(
        0.22,       // k [W/m·K]
        5200.0,     // cp [J/kg·K]
        8.0,        // rho [kg/m³] (constant nominal at 8 MPa)
        3.0e-5,     // mu [Pa·s]
        0.70,       // Pr [-]
        "helium"
    );
}

CoolantProperties CoolantProperties::water() {
    // Water properties at 15 MPa (subcritical)
    return CoolantProperties(
        {0.6, 0.001, -5.0e-7},     // k: W/m·K
        {4200.0, 1.0},              // cp: J/kg·K
        {1000.0, -0.3},             // rho: kg/m³
        {1.0e-3, -1.0e-6},          // mu: Pa·s
        {7.0, -0.01},               // Pr
        300.0, 600.0, "water"
    );
}

CoolantProperties CoolantProperties::liquid_metal() {
    // Lithium-lead eutectic (Li-Pb) properties
    return CoolantProperties(
        {15.0, 0.01},               // k: W/m·K (high conductivity)
        {200.0, 0.1},               // cp: J/kg·K
        {9500.0, -1.0},             // rho: kg/m³ (dense)
        {1.5e-3, 1.0e-6},           // mu: Pa·s
        {0.02, 1.0e-5},             // Pr (very low)
        500.0, 800.0, "liquid_metal"
    );
}