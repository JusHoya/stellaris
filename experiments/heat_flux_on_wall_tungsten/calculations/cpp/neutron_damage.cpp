#include "neutron_damage.h"
#include <algorithm>
#include <stdexcept>

NeutronDamageModel::NeutronDamageModel(
    const std::string& material_name,
    double displacement_threshold,
    double damage_efficiency,
    double k_degradation_rate,
    double swelling_rate,
    double embrittlement_rate,
    double max_dpa_lifetime,
    double average_neutron_energy
) : material_name_(material_name),
    displacement_threshold_(displacement_threshold),
    damage_efficiency_(damage_efficiency),
    k_degradation_rate_(k_degradation_rate),
    swelling_rate_(swelling_rate),
    embrittlement_rate_(embrittlement_rate),
    max_dpa_lifetime_(max_dpa_lifetime),
    average_neutron_energy_(average_neutron_energy)
{
    // Validate parameters
    if (displacement_threshold_ <= 0.0 || damage_efficiency_ <= 0.0 ||
        k_degradation_rate_ < 0.0 || swelling_rate_ < 0.0 ||
        embrittlement_rate_ < 0.0 || max_dpa_lifetime_ <= 0.0) {
        throw std::invalid_argument("Invalid neutron damage model parameters");
    }
}

double NeutronDamageModel::calculate_dpa(double neutron_flux, double exposure_time) const {
    // DPA calculation based on NRT (Norgett-Robinson-Torrens) model
    // DPA = (neutron_flux * exposure_time * damage_efficiency) / (displacement_threshold * atomic_density)
    // Simplified: DPA ≈ flux * time * efficiency * energy_factor / threshold
    
    // Energy factor: higher energy neutrons cause more damage
    double energy_factor = average_neutron_energy_ / 1.0; // Normalize to 1 MeV
    
    // Atomic density approximation (atoms/m³) - typical for metals ~10^28
    double atomic_density = 1.0e28; // atoms/m³
    
    // NRT model: DPA = (φt * σ_d * E_d) / (2 * E_d_threshold)
    // Simplified for fusion neutrons (14.1 MeV average)
    double dpa = (neutron_flux * exposure_time * damage_efficiency_ * energy_factor) /
                 (displacement_threshold_ * atomic_density * 1.6e-19); // Convert eV to J
    
    // More practical formula for fusion applications
    // Typical: 1 MW/m² neutron wall loading ≈ 10^18 n/m²·s
    // DPA rate ≈ 10^-6 to 10^-5 DPA/s for typical fusion conditions
    double dpa_rate = neutron_flux * 2.0e-25 * damage_efficiency_; // Simplified scaling
    return dpa_rate * exposure_time;
}

double NeutronDamageModel::calculate_conductivity_reduction(double dpa) const {
    // Exponential degradation model
    // k(dpa) = k0 * exp(-k_degradation_rate * dpa)
    // Clamp to prevent negative values
    // neutron_damage.cpp (reduction floor 0.5 instead of 0.1)
    double reduction = std::exp(-k_degradation_rate_ * dpa);
    return std::max(0.5, reduction);
}

double NeutronDamageModel::calculate_swelling(double dpa) const {
    // Linear swelling model (can be made more sophisticated)
    return std::min(0.02, swelling_rate_ * dpa);
}

double NeutronDamageModel::calculate_embrittlement(double dpa) const {
    // Exponential embrittlement model
    // Factor: 1.0 = no embrittlement, 0.0 = complete embrittlement
    double factor = std::exp(-embrittlement_rate_ * dpa);
    return std::max(0.3, std::min(1.0, factor));
}

NeutronDamageResult NeutronDamageModel::calculate_damage(
    double neutron_flux,
    double exposure_time
) const {
    NeutronDamageResult result;
    result.neutron_flux = neutron_flux;
    result.exposure_time = exposure_time;
    result.dpa = calculate_dpa(neutron_flux, exposure_time);
    result.thermal_conductivity_reduction = calculate_conductivity_reduction(result.dpa);
    result.swelling_strain = calculate_swelling(result.dpa);
    result.embrittlement_factor = calculate_embrittlement(result.dpa);
    result.lifetime_exceeded = (result.dpa >= max_dpa_lifetime_);
    
    return result;
}

std::vector<NeutronDamageResult> NeutronDamageModel::calculate_damage_history(
    double neutron_flux,
    double total_time,
    int time_steps
) const {
    std::vector<NeutronDamageResult> history;
    history.reserve(time_steps);
    
    double dt = total_time / time_steps;
    for (int i = 0; i <= time_steps; ++i) {
        double t = i * dt;
        history.push_back(calculate_damage(neutron_flux, t));
    }
    
    return history;
}

double NeutronDamageModel::predict_lifetime(double neutron_flux) const {
    // Calculate time to reach max_dpa_lifetime_
    // From: dpa = dpa_rate * time
    // time = max_dpa / dpa_rate
    
    double dpa_rate = neutron_flux * 2.0e-25 * damage_efficiency_;
    if (dpa_rate <= 0.0) {
        return 1.0e10; // Infinite lifetime for zero flux
    }
    
    return max_dpa_lifetime_ / dpa_rate;
}

MaterialProperties NeutronDamageModel::get_damaged_material(
    const MaterialProperties& base_material,
    double dpa
) const {
    // Create a copy of the material
    MaterialProperties damaged = base_material;
    
    // Modify thermal conductivity coefficients to account for damage
    // This is a simplified approach - in reality, we'd need to modify
    // the polynomial coefficients or create a wrapper
    
    // For now, return the base material
    // The reduction factor should be applied during thermal analysis
    return damaged;
}

NeutronDamageModel NeutronDamageModel::tungsten() {
    return NeutronDamageModel(
        "tungsten",
        40.0,      // Displacement threshold (eV)
        0.8,       // Damage efficiency
        0.05,      // k degradation rate (5% per DPA)
        0.0005,      // Swelling rate (0.05% per DPA)
        0.03,       // Embrittlement rate
        20.0,       // Max DPA lifetime
        14.1       // Average neutron energy (MeV) - D-T fusion
    );
}

NeutronDamageModel NeutronDamageModel::steel() {
    return NeutronDamageModel(
        "steel",
        30.0,      // Lower threshold for steel
        0.9,       // Higher efficiency
        0.20,      // Higher k degradation
        0.02,      // Higher swelling
        0.25,      // Higher embrittlement
        3.0,       // Lower max DPA
        14.1
    );
}