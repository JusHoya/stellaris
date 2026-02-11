#include "cooling_channel.h"
#include <cmath>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

CoolingChannel::CoolingChannel(double diameter, double spacing, double length,
                               const CoolantProperties& coolant, int num_channels)
    : channel_diameter_(diameter), channel_spacing_(spacing), channel_length_(length),
      num_channels_(num_channels), coolant_(coolant),
      flow_velocity_(10.0), mass_flow_rate_(0.0), use_velocity_(true),
      surface_roughness_(1.0e-6) {  // Smooth surface default
}

void CoolingChannel::set_flow_velocity(double velocity) {
    flow_velocity_ = velocity;
    use_velocity_ = true;
}

void CoolingChannel::set_mass_flow_rate(double mass_flow) {
    mass_flow_rate_ = mass_flow;
    use_velocity_ = false;
}

double CoolingChannel::calculate_reynolds_number(double T_coolant) const {
    double T_K = T_coolant + 273.15;
    double rho = coolant_.density_celsius(T_coolant);
    double mu = coolant_.viscosity_celsius(T_coolant);
    
    double V = flow_velocity_;
    if (!use_velocity_) {
        // Calculate velocity from mass flow rate
        double A_cross = M_PI * channel_diameter_ * channel_diameter_ / 4.0;
        V = mass_flow_rate_ / (rho * A_cross);
    }
    
    if (mu <= 0.0 || channel_diameter_ <= 0.0) return 0.0;
    
    return (rho * V * channel_diameter_) / mu;
}

double CoolingChannel::calculate_friction_factor(double Re, double T_coolant) const {
    if (Re <= 0.0) return 0.0;
    
    double relative_roughness = surface_roughness_ / channel_diameter_;
    
    if (Re < 2300.0) {
        // Laminar flow: f = 64/Re
        return 64.0 / Re;
    } else {
        // Turbulent flow: Colebrook equation (approximation)
        // Simplified Swamee-Jain: f = 0.25 / [log10(ε/(3.7D) + 5.74/Re^0.9)]^2
        double term = relative_roughness / 3.7 + 5.74 / std::pow(Re, 0.9);
        return 0.25 / std::pow(std::log10(term), 2.0);
    }
}

double CoolingChannel::calculate_nusselt_number(double Re, double Pr, double T_coolant) const {
    if (Re <= 0.0 || Pr <= 0.0) return 0.0;
    
    if (Re < 2300.0) {
        // Laminar flow: Sieder-Tate correlation (constant wall temperature)
        // Nu = 3.66 for fully developed flow, or Gz^(-1/3) for developing
        // Simplified: Nu = 3.66 + (0.0668 * (D/L) * Re * Pr) / (1 + 0.04 * ((D/L) * Re * Pr)^(2/3))
        double Gz = (channel_diameter_ / channel_length_) * Re * Pr;
        if (Gz < 0.01) {
            return 3.66;  // Fully developed
        } else {
            return 3.66 + (0.0668 * Gz) / (1.0 + 0.04 * std::pow(Gz, 2.0/3.0));
        }
    } else {
        // Turbulent flow: Dittus-Boelter correlation (heating: n=0.4, cooling: n=0.3)
        // Nu = 0.023 * Re^0.8 * Pr^0.4 (for heating)
        return 0.023 * std::pow(Re, 0.8) * std::pow(Pr, 0.4);
    }
}

double CoolingChannel::calculate_heat_transfer_coefficient(double Nu, double T_coolant) const {
    if (channel_diameter_ <= 0.0) return 0.0;
    double k = coolant_.thermal_conductivity_celsius(T_coolant);
    return (Nu * k) / channel_diameter_;
}

CoolingChannelResult CoolingChannel::analyze(double T_coolant, double heat_flux) const {
    CoolingChannelResult result;
    
    double T_K = T_coolant + 273.15;
    double rho = coolant_.density_celsius(T_coolant);
    double mu = coolant_.viscosity_celsius(T_coolant);
    double Pr = coolant_.prandtl_number_celsius(T_coolant);
    
    // Calculate flow velocity if using mass flow rate
    double V = flow_velocity_;
    if (!use_velocity_) {
        double A_cross = M_PI * channel_diameter_ * channel_diameter_ / 4.0;
        V = mass_flow_rate_ / (rho * A_cross);
    }
    
    // Reynolds number
    result.reynolds_number = calculate_reynolds_number(T_coolant);
    result.is_turbulent = (result.reynolds_number >= 2300.0);
    
    // Nusselt number
    result.nusselt_number = calculate_nusselt_number(result.reynolds_number, Pr, T_coolant);
    
    // Heat transfer coefficient
    result.heat_transfer_coefficient = calculate_heat_transfer_coefficient(result.nusselt_number, T_coolant);
    
    // Friction factor
    result.friction_factor = calculate_friction_factor(result.reynolds_number, T_coolant);
    
    // Pressure drop: ΔP = f * (L/D) * (ρV²/2)
    double A_cross = M_PI * channel_diameter_ * channel_diameter_ / 4.0;
    result.mass_flow_rate = rho * V * A_cross;
    result.pressure_drop = result.friction_factor * (channel_length_ / channel_diameter_) * 
                          (rho * V * V / 2.0);
    
    // Pumping power: P = ṁ * ΔP / ρ = V * A * ΔP
    result.pumping_power = result.mass_flow_rate * result.pressure_drop / rho;
    
    // Coolant temperature rise (if heat flux provided)
    if (heat_flux > 0.0 && result.mass_flow_rate > 0.0) {
        double cp = coolant_.specific_heat_celsius(T_coolant);
        // Heat removed per channel: Q = q" * A_wall_per_channel
        // The heat flux q" is on the first wall surface (plasma-facing)
        // Each channel removes heat from a wall area based on channel spacing
        // For channels running along the wall: A_wall_per_channel = spacing * channel_length
        // This represents the wall area that each channel is responsible for cooling
        double A_wall_per_channel = channel_spacing_ * channel_length_;
        double Q = heat_flux * A_wall_per_channel;  // Heat removed by this channel
        // Energy balance: Q = ṁ * cp * ΔT
        // Therefore: ΔT = Q / (ṁ * cp)
        if (result.mass_flow_rate > 0.0 && cp > 0.0) {
            result.coolant_temperature_rise = Q / (result.mass_flow_rate * cp);
        } else {
            result.coolant_temperature_rise = 0.0;
        }
    }
    
    return result;
}

double CoolingChannel::get_heat_transfer_coefficient(double T_coolant) const {
    CoolingChannelResult result = analyze(T_coolant);
    return result.heat_transfer_coefficient;
}

double CoolingChannel::get_pressure_drop(double T_coolant) const {
    CoolingChannelResult result = analyze(T_coolant);
    return result.pressure_drop;
}

double CoolingChannel::get_pumping_power(double T_coolant) const {
    CoolingChannelResult result = analyze(T_coolant);
    return result.pumping_power;
}