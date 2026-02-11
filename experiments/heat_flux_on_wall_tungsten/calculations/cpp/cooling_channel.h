#pragma once
#include "coolant_properties.h"
#include <string>

/**
 * @brief Structure to hold cooling channel analysis results
 */
struct CoolingChannelResult {
    double heat_transfer_coefficient;  // h in W/m²·K
    double reynolds_number;            // Re
    double nusselt_number;              // Nu
    double pressure_drop;                // ΔP in Pa
    double pumping_power;               // P_pump in W
    double mass_flow_rate;              // ṁ in kg/s
    double friction_factor;             // f
    double coolant_temperature_rise;    // ΔT_coolant in K
    bool is_turbulent;                 // Flow regime
    
    CoolingChannelResult() : heat_transfer_coefficient(0.0), reynolds_number(0.0),
                            nusselt_number(0.0), pressure_drop(0.0), pumping_power(0.0),
                            mass_flow_rate(0.0), friction_factor(0.0),
                            coolant_temperature_rise(0.0), is_turbulent(false) {}
};

/**
 * @brief Cooling channel geometry and flow analysis
 * 
 * Calculates convective heat transfer coefficients based on:
 * - Channel geometry (diameter, spacing, length)
 * - Flow conditions (velocity, mass flow rate)
 * - Coolant properties
 * - Flow regime (laminar/turbulent)
 */
class CoolingChannel {
private:
    // Geometry
    double channel_diameter_;      // D in meters
    double channel_spacing_;       // Pitch P in meters
    double channel_length_;        // L in meters
    int num_channels_;             // Number of parallel channels
    
    // Flow properties
    double flow_velocity_;         // V in m/s (optional, can be calculated from mass flow)
    double mass_flow_rate_;         // ṁ in kg/s per channel
    bool use_velocity_;            // Whether to use velocity or mass flow rate
    
    // Coolant
    CoolantProperties coolant_;
    
    // Surface roughness (for friction factor)
    double surface_roughness_;      // ε in meters (default: smooth)
    
    /**
     * @brief Calculate Reynolds number
     */
    double calculate_reynolds_number(double T_coolant) const;
    
    /**
     * @brief Calculate friction factor (Moody chart approximation)
     */
    double calculate_friction_factor(double Re, double T_coolant) const;
    
    /**
     * @brief Calculate Nusselt number (Dittus-Boelter for turbulent, Sieder-Tate for laminar)
     */
    double calculate_nusselt_number(double Re, double Pr, double T_coolant) const;
    
    /**
     * @brief Calculate heat transfer coefficient from Nusselt number
     */
    double calculate_heat_transfer_coefficient(double Nu, double T_coolant) const;

public:
    /**
     * @brief Constructor
     * @param diameter Channel diameter in meters
     * @param spacing Channel spacing/pitch in meters
     * @param length Channel length in meters
     * @param coolant Coolant properties
     * @param num_channels Number of parallel channels (default: 1)
     */
    CoolingChannel(double diameter, double spacing, double length,
                   const CoolantProperties& coolant,
                   int num_channels = 1);
    
    /**
     * @brief Set flow velocity (m/s)
     */
    void set_flow_velocity(double velocity);
    
    /**
     * @brief Set mass flow rate per channel (kg/s)
     */
    void set_mass_flow_rate(double mass_flow);
    
    /**
     * @brief Set surface roughness (meters)
     */
    void set_surface_roughness(double roughness) { surface_roughness_ = roughness; }
    
    /**
     * @brief Analyze cooling channel at given coolant temperature
     * @param T_coolant Coolant bulk temperature in °C
     * @param heat_flux Heat flux being removed in W/m² (for temperature rise calculation)
     * @return CoolingChannelResult with all calculated properties
     */
    CoolingChannelResult analyze(double T_coolant, double heat_flux = 0.0) const;
    
    /**
     * @brief Get heat transfer coefficient at coolant temperature
     * @param T_coolant Coolant temperature in °C
     * @return Heat transfer coefficient in W/m²·K
     */
    double get_heat_transfer_coefficient(double T_coolant) const;
    
    /**
     * @brief Get pressure drop at coolant temperature
     * @param T_coolant Coolant temperature in °C
     * @return Pressure drop in Pa
     */
    double get_pressure_drop(double T_coolant) const;
    
    /**
     * @brief Get pumping power at coolant temperature
     * @param T_coolant Coolant temperature in °C
     * @return Pumping power in W
     */
    double get_pumping_power(double T_coolant) const;
    
    // Getters
    double get_diameter() const { return channel_diameter_; }
    double get_spacing() const { return channel_spacing_; }
    double get_length() const { return channel_length_; }
    int get_num_channels() const { return num_channels_; }
    double get_flow_velocity() const { return flow_velocity_; }
    double get_mass_flow_rate() const { return mass_flow_rate_; }
    CoolantProperties get_coolant() const { return coolant_; }
    
    // Setters
    void set_diameter(double diameter) { channel_diameter_ = diameter; }
    void set_spacing(double spacing) { channel_spacing_ = spacing; }
    void set_length(double length) { channel_length_ = length; }
    void set_num_channels(int num) { num_channels_ = num; }
};