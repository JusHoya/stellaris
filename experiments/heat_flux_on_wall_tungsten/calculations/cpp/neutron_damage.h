#pragma once
#include <vector>
#include <string>
#include <cmath>
#include "material_properties.h"

/**
 * @brief Structure to hold neutron damage results
 */
struct NeutronDamageResult {
    double dpa;                          // Displacement per atom
    double exposure_time;                // Exposure time (seconds)
    double neutron_flux;                 // Neutron flux (n/m²·s)
    double thermal_conductivity_reduction;  // Reduction factor for k
    double swelling_strain;              // Volumetric swelling strain
    double embrittlement_factor;          // Embrittlement factor (0-1)
    bool lifetime_exceeded;              // Whether material lifetime is exceeded
    
    NeutronDamageResult() : dpa(0.0), exposure_time(0.0), neutron_flux(0.0),
                           thermal_conductivity_reduction(1.0), swelling_strain(0.0),
                           embrittlement_factor(1.0), lifetime_exceeded(false) {}
};

/**
 * @brief Neutron damage model for fusion reactor materials
 * 
 * Models radiation damage effects including:
 * - Displacement per atom (DPA) accumulation
 * - Thermal conductivity degradation
 * - Material swelling
 * - Embrittlement
 * - Lifetime predictions
 */
class NeutronDamageModel {
private:
    std::string material_name_;
    
    // Material-specific damage parameters
    double displacement_threshold_;      // Displacement threshold energy (eV)
    double damage_efficiency_;           // Damage efficiency factor
    double k_degradation_rate_;          // Thermal conductivity degradation rate per DPA
    double swelling_rate_;               // Swelling rate per DPA
    double embrittlement_rate_;          // Embrittlement rate per DPA
    double max_dpa_lifetime_;            // Maximum DPA before failure
    
    // Neutron spectrum parameters
    double average_neutron_energy_;      // Average neutron energy (MeV)
    
    /**
     * @brief Calculate displacement per atom from neutron flux and time
     * @param neutron_flux Neutron flux (n/m²·s)
     * @param exposure_time Exposure time (seconds)
     * @return Displacement per atom (DPA)
     */
    double calculate_dpa(double neutron_flux, double exposure_time) const;
    
    /**
     * @brief Calculate thermal conductivity reduction factor
     * @param dpa Displacement per atom
     * @return Reduction factor (1.0 = no reduction, 0.0 = complete loss)
     */
    double calculate_conductivity_reduction(double dpa) const;
    
    /**
     * @brief Calculate volumetric swelling strain
     * @param dpa Displacement per atom
     * @return Swelling strain (dimensionless)
     */
    double calculate_swelling(double dpa) const;
    
    /**
     * @brief Calculate embrittlement factor
     * @param dpa Displacement per atom
     * @return Embrittlement factor (1.0 = no embrittlement, 0.0 = complete embrittlement)
     */
    double calculate_embrittlement(double dpa) const;

public:
    /**
     * @brief Constructor with material-specific parameters
     * @param material_name Material name
     * @param displacement_threshold Displacement threshold energy (eV)
     * @param damage_efficiency Damage efficiency factor
     * @param k_degradation_rate Thermal conductivity degradation rate per DPA
     * @param swelling_rate Swelling rate per DPA
     * @param embrittlement_rate Embrittlement rate per DPA
     * @param max_dpa_lifetime Maximum DPA before failure
     * @param average_neutron_energy Average neutron energy (MeV)
     */
    NeutronDamageModel(
        const std::string& material_name = "tungsten",
        double displacement_threshold = 40.0,      // Typical for tungsten
        double damage_efficiency = 0.8,
        double k_degradation_rate = 0.05,  // 5%/DPA, saturating later
        double swelling_rate = 0.0005,  // 0.05% per DPA
        double embrittlement_rate = 0.03,
        double max_dpa_lifetime = 20.0,
        double average_neutron_energy = 14.1        // D-T fusion neutron energy
    );
    
    /**
     * @brief Calculate neutron damage for given exposure
     * @param neutron_flux Neutron flux (n/m²·s)
     * @param exposure_time Exposure time (seconds)
     * @return NeutronDamageResult with all calculated values
     */
    NeutronDamageResult calculate_damage(double neutron_flux, double exposure_time) const;
    
    /**
     * @brief Calculate time-dependent damage accumulation
     * @param neutron_flux Neutron flux (n/m²·s) - can be time-varying
     * @param total_time Total exposure time (seconds)
     * @param time_steps Number of time steps
     * @return Vector of NeutronDamageResult at each time step
     */
    std::vector<NeutronDamageResult> calculate_damage_history(
        double neutron_flux,
        double total_time,
        int time_steps = 100
    ) const;
    
    /**
     * @brief Predict material lifetime based on neutron flux
     * @param neutron_flux Neutron flux (n/m²·s)
     * @return Time to failure (seconds)
     */
    double predict_lifetime(double neutron_flux) const;
    
    /**
     * @brief Get modified material properties accounting for damage
     * @param base_material Original MaterialProperties object
     * @param dpa Current displacement per atom
     * @return Modified MaterialProperties with degraded properties
     */
    MaterialProperties get_damaged_material(
        const MaterialProperties& base_material,
        double dpa
    ) const;
    
    /**
     * @brief Create default tungsten damage model
     */
    static NeutronDamageModel tungsten();
    
    /**
     * @brief Create default steel damage model
     */
    static NeutronDamageModel steel();
    
    // Getters
    std::string get_material_name() const { return material_name_; }
    double get_max_dpa_lifetime() const { return max_dpa_lifetime_; }
};