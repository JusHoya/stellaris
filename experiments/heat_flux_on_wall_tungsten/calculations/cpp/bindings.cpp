#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include <pybind11/numpy.h>
#include <functional>
#include <thermal_analysis.h>
#include <material_properties.h>
#include <neutron_damage.h>
#include <coolant_properties.h>
#include <cooling_channel.h>

namespace py = pybind11;

PYBIND11_MODULE(thermal_analysis_py, m) {
    m.doc() = "Thermal analysis C++ backend for fusion reactor first wall calculations";
    
    // Expose MaterialProperties class
    py::class_<MaterialProperties>(m, "MaterialProperties")
        .def(py::init<double, const std::string&>(),
             py::arg("k") = 170.0,
             py::arg("material_name") = "tungsten",
             "Constructor with constant properties")
        .def(py::init<const std::vector<double>&, double, double, const std::string&>(),
             py::arg("k_coeffs"),
             py::arg("T_min") = 300.0,
             py::arg("T_max") = 2500.0,
             py::arg("material_name") = "tungsten",
             "Constructor with temperature-dependent properties")
        // Phase 4: Constructor with extended properties (k, cp, and rho)
        .def(py::init<const std::vector<double>&, const std::vector<double>&, const std::vector<double>&, double, double, const std::string&>(),
             py::arg("k_coeffs"),
             py::arg("cp_coeffs"),
             py::arg("rho_coeffs"),
             py::arg("T_min") = 300.0,
             py::arg("T_max") = 2500.0,
             py::arg("material_name") = "tungsten",
             "Constructor with extended properties (Phase 4): k, cp, and rho")             
        .def("thermal_conductivity", &MaterialProperties::thermal_conductivity,
             py::arg("T"),  // Temperature in Kelvin
             "Get thermal conductivity at temperature T (Kelvin)")
        .def("thermal_conductivity_celsius", &MaterialProperties::thermal_conductivity_celsius,
             py::arg("T_C"),  // Temperature in Celsius
             "Get thermal conductivity at temperature T (Celsius)")
        .def("set_temperature_dependent", &MaterialProperties::set_temperature_dependent,
             py::arg("enable"),
             "Enable or disable temperature-dependent properties")
        .def("is_temperature_dependent", &MaterialProperties::is_temperature_dependent,
             "Check if temperature-dependent properties are enabled")
        .def("get_material_name", &MaterialProperties::get_material_name,
             "Get material name")
        .def("get_constant_conductivity", &MaterialProperties::get_constant_conductivity,
             "Get constant thermal conductivity (fallback value)")
        .def("get_min_temperature", &MaterialProperties::get_min_temperature,
             "Get minimum valid temperature (Kelvin)")
        .def("get_max_temperature", &MaterialProperties::get_max_temperature,
             "Get maximum valid temperature (Kelvin)")
        .def("is_temperature_valid", &MaterialProperties::is_temperature_valid,
             py::arg("T"),
             "Check if temperature is within valid range (Kelvin)")
        .def("get_temperature_warning", &MaterialProperties::get_temperature_warning,
             py::arg("T"),
             "Get warning message if temperature is outside valid range (Kelvin)")
        // Phase 4: Extended properties
        .def("specific_heat", &MaterialProperties::specific_heat,
             py::arg("T"),
             "Get specific heat capacity at temperature T (Kelvin) - Phase 4")
        .def("specific_heat_celsius", &MaterialProperties::specific_heat_celsius,
             py::arg("T_C"),
             "Get specific heat capacity at temperature T (Celsius) - Phase 4")
        .def("density", &MaterialProperties::density,
             py::arg("T"),
             "Get density at temperature T (Kelvin) - Phase 4")
        .def("density_celsius", &MaterialProperties::density_celsius,
             py::arg("T_C"),
             "Get density at temperature T (Celsius) - Phase 4")
        .def("thermal_diffusivity", &MaterialProperties::thermal_diffusivity,
             py::arg("T"),
             "Get thermal diffusivity α = k/(ρ*cp) at temperature T (Kelvin) - Phase 4")
        .def("thermal_diffusivity_celsius", &MaterialProperties::thermal_diffusivity_celsius,
             py::arg("T_C"),
             "Get thermal diffusivity at temperature T (Celsius) - Phase 4")
        .def("has_specific_heat", &MaterialProperties::has_specific_heat,
             "Check if specific heat capacity is defined - Phase 4")
        .def("has_density", &MaterialProperties::has_density,
             "Check if density is defined - Phase 4")
        .def("get_constant_specific_heat", &MaterialProperties::get_constant_specific_heat,
             "Get constant specific heat capacity - Phase 4")
        .def("get_constant_density", &MaterialProperties::get_constant_density,
             "Get constant density - Phase 4")
        .def_static("tungsten", &MaterialProperties::tungsten,
                    "Create default tungsten material properties");
    
    // Expose ThermalResult struct
    py::class_<ThermalResult>(m, "ThermalResult")
        .def(py::init<>())
        .def_readwrite("max_temperature", &ThermalResult::max_temperature)
        .def_readwrite("back_surface_temp", &ThermalResult::back_surface_temp)
        .def_readwrite("temperature_drop", &ThermalResult::temperature_drop)
        .def_readwrite("temperature_profile", &ThermalResult::temperature_profile)
        .def_readwrite("iterations", &ThermalResult::iterations)
        .def_readwrite("converged", &ThermalResult::converged)
        .def_readwrite("final_error", &ThermalResult::final_error)  // Phase 2
        .def_readwrite("convergence_history", &ThermalResult::convergence_history);  // Phase 2
    
    // TransientResult bindings
    py::class_<TransientResult>(m, "TransientResult")
        .def(py::init<>())
        .def_readwrite("time_points", &TransientResult::time_points)
        .def_readwrite("temperature_history", &TransientResult::temperature_history)
        .def_readwrite("max_temperature_history", &TransientResult::max_temperature_history)
        .def_readwrite("back_surface_temp_history", &TransientResult::back_surface_temp_history)
        .def_readwrite("final_time", &TransientResult::final_time)
        .def_readwrite("time_steps", &TransientResult::time_steps)
        .def_readwrite("converged", &TransientResult::converged);
        
    // Expose ThermalAnalyzer class
    py::class_<ThermalAnalyzer>(m, "ThermalAnalyzer")
        .def(py::init<double, double, double>(),
             py::arg("k") = 170.0,
             py::arg("h") = 7000.0,
             py::arg("thickness") = 0.01,
             "Constructor with constant properties (backward compatible)")
        .def(py::init<const MaterialProperties&, double, double, bool>(),
             py::arg("material"),
             py::arg("h") = 7000.0,
             py::arg("thickness") = 0.01,
             py::arg("use_temp_dependent") = true,
             "Constructor with material properties object")
        .def("analyze", &ThermalAnalyzer::analyze,
             py::arg("heat_flux"),
             py::arg("coolant_temp"),
             "Perform thermal analysis\n"
             "Args:\n"
             "  heat_flux: Heat flux (W/m²)\n"
             "  coolant_temp: Coolant temperature (°C)\n"
             "Returns:\n"
             "  ThermalResult object")
        .def("compute_profile", &ThermalAnalyzer::compute_profile,
             py::arg("heat_flux"),
             py::arg("coolant_temp"),
             py::arg("n_points") = 100,
             "Compute temperature profile through wall")
        .def("save_results", &ThermalAnalyzer::save_results,
             py::arg("result"),
             py::arg("filename"),
             "Save results to CSV file")
        .def("get_thermal_conductivity", &ThermalAnalyzer::get_thermal_conductivity,
             "Get thermal conductivity (W/m·K) at reference temperature")
        .def("get_thermal_conductivity_at_temp", &ThermalAnalyzer::get_thermal_conductivity_at_temp,
             py::arg("T_C"),
             "Get thermal conductivity at specific temperature (Celsius)")
        .def("get_heat_transfer_coefficient", &ThermalAnalyzer::get_heat_transfer_coefficient,
             "Get heat transfer coefficient (W/m²·K)")
        .def("get_thickness", &ThermalAnalyzer::get_thickness,
             "Get wall thickness (m)")
        .def("get_material_properties", &ThermalAnalyzer::get_material_properties,
             "Get material properties object")
        .def("is_temperature_dependent", &ThermalAnalyzer::is_temperature_dependent,
             "Check if temperature-dependent properties are enabled")
        .def("set_temperature_dependent", &ThermalAnalyzer::set_temperature_dependent,
             py::arg("enable"),
             "Enable or disable temperature-dependent properties")
        .def("set_heat_transfer_coefficient", &ThermalAnalyzer::set_heat_transfer_coefficient,
             py::arg("h"),
             "Set heat transfer coefficient (W/m²·K)")
        .def("set_max_iterations", &ThermalAnalyzer::set_max_iterations,
             py::arg("max_iter"),
             "Set maximum iterations for solver")
        .def("set_convergence_tolerance", &ThermalAnalyzer::set_convergence_tolerance,
             py::arg("tolerance"),
             "Set convergence tolerance")
        .def("set_store_convergence_history", &ThermalAnalyzer::set_store_convergence_history,
             py::arg("enable"),
             "Enable/disable storing convergence history (Phase 2)")
        .def("set_adaptive_iteration", &ThermalAnalyzer::set_adaptive_iteration,
             py::arg("enable"),
             "Enable/disable adaptive iteration near plasma surface (Phase 2)")
        .def("get_store_convergence_history", &ThermalAnalyzer::get_store_convergence_history,
             "Check if convergence history storage is enabled")
        .def("get_adaptive_iteration", &ThermalAnalyzer::get_adaptive_iteration,
             "Check if adaptive iteration is enabled")
        .def("analyze_transient", 
             [](ThermalAnalyzer& self, 
                const std::vector<double>& initial_temp,
                py::object heat_flux_func,
                py::object coolant_temp_func,
                double total_time,
                double dt = 0.0,
                int n_spatial_points = 100) -> TransientResult {
                 // Convert Python callables to std::function
                 std::function<double(double)> heat_flux_wrapper = 
                     [heat_flux_func](double t) -> double {
                         return py::cast<double>(heat_flux_func(t));
                     };
                 std::function<double(double)> coolant_temp_wrapper = 
                     [coolant_temp_func](double t) -> double {
                         return py::cast<double>(coolant_temp_func(t));
                     };
                 return self.analyze_transient(initial_temp, heat_flux_wrapper, 
                                               coolant_temp_wrapper, total_time, 
                                               dt, n_spatial_points);
             },
             "Perform transient thermal analysis",
             py::arg("initial_temp"),
             py::arg("heat_flux_func"),
             py::arg("coolant_temp_func"),
             py::arg("total_time"),
             py::arg("dt") = 0.0,
             py::arg("n_spatial_points") = 100)
        .def("analyze_startup", &ThermalAnalyzer::analyze_startup,
             "Perform startup analysis",
             py::arg("initial_temp"),
             py::arg("heat_flux"),
             py::arg("coolant_temp"),
             py::arg("total_time"),
             py::arg("dt") = 0.0,
             py::arg("n_spatial_points") = 100)
        .def("analyze_shutdown", &ThermalAnalyzer::analyze_shutdown,
             "Perform shutdown analysis",
             py::arg("initial_temp"),
             py::arg("coolant_temp"),
             py::arg("total_time"),
             py::arg("dt") = 0.0,
             py::arg("n_spatial_points") = 100);
    // Add neutron damage bindings
    py::class_<NeutronDamageResult>(m, "NeutronDamageResult")
        .def_readwrite("dpa", &NeutronDamageResult::dpa)
        .def_readwrite("exposure_time", &NeutronDamageResult::exposure_time)
        .def_readwrite("neutron_flux", &NeutronDamageResult::neutron_flux)
        .def_readwrite("thermal_conductivity_reduction", &NeutronDamageResult::thermal_conductivity_reduction)
        .def_readwrite("swelling_strain", &NeutronDamageResult::swelling_strain)
        .def_readwrite("embrittlement_factor", &NeutronDamageResult::embrittlement_factor)
        .def_readwrite("lifetime_exceeded", &NeutronDamageResult::lifetime_exceeded);

    py::class_<NeutronDamageModel>(m, "NeutronDamageModel")
        .def(py::init<const std::string&, double, double, double, double, double, double, double>(),
             py::arg("material_name") = "tungsten",
             py::arg("displacement_threshold") = 40.0,
             py::arg("damage_efficiency") = 0.8,
             py::arg("k_degradation_rate") = 0.15,
             py::arg("swelling_rate") = 0.01,
             py::arg("embrittlement_rate") = 0.2,
             py::arg("max_dpa_lifetime") = 5.0,
             py::arg("average_neutron_energy") = 14.1)
        .def("calculate_damage", &NeutronDamageModel::calculate_damage)
        .def("calculate_damage_history", &NeutronDamageModel::calculate_damage_history)
        .def("predict_lifetime", &NeutronDamageModel::predict_lifetime)
        .def("get_damaged_material", &NeutronDamageModel::get_damaged_material)
        .def_static("tungsten", &NeutronDamageModel::tungsten)
        .def_static("steel", &NeutronDamageModel::steel)
        .def("get_material_name", &NeutronDamageModel::get_material_name)
        .def("get_max_dpa_lifetime", &NeutronDamageModel::get_max_dpa_lifetime);

    // Expose CoolantProperties class
    py::class_<CoolantProperties>(m, "CoolantProperties")
        .def(py::init<double, double, double, double, double, const std::string&>(),
             py::arg("k") = 0.15, py::arg("cp") = 5193.0, py::arg("rho") = 3.5,
             py::arg("mu") = 2.0e-5, py::arg("pr") = 0.66,
             py::arg("coolant_name") = "helium",
             "Constructor with constant properties")
        .def(py::init<const std::vector<double>&, const std::vector<double>&,
                      const std::vector<double>&, const std::vector<double>&,
                      const std::vector<double>&, double, double, const std::string&>(),
             py::arg("k_coeffs"), py::arg("cp_coeffs"), py::arg("rho_coeffs"),
             py::arg("mu_coeffs"), py::arg("pr_coeffs"),
             py::arg("T_min") = 300.0, py::arg("T_max") = 1000.0,
             py::arg("coolant_name") = "helium",
             "Constructor with temperature-dependent properties")
        .def("thermal_conductivity", &CoolantProperties::thermal_conductivity,
             py::arg("T"), "Get thermal conductivity at T (Kelvin)")
        .def("thermal_conductivity_celsius", &CoolantProperties::thermal_conductivity_celsius,
             py::arg("T_C"), "Get thermal conductivity at T (Celsius)")
        .def("specific_heat", &CoolantProperties::specific_heat,
             py::arg("T"), "Get specific heat at T (Kelvin)")
        .def("specific_heat_celsius", &CoolantProperties::specific_heat_celsius,
             py::arg("T_C"), "Get specific heat at T (Celsius)")
        .def("density", &CoolantProperties::density,
             py::arg("T"), "Get density at T (Kelvin)")
        .def("density_celsius", &CoolantProperties::density_celsius,
             py::arg("T_C"), "Get density at T (Celsius)")
        .def("viscosity", &CoolantProperties::viscosity,
             py::arg("T"), "Get viscosity at T (Kelvin)")
        .def("viscosity_celsius", &CoolantProperties::viscosity_celsius,
             py::arg("T_C"), "Get viscosity at T (Celsius)")
        .def("prandtl_number", &CoolantProperties::prandtl_number,
             py::arg("T"), "Get Prandtl number at T (Kelvin)")
        .def("prandtl_number_celsius", &CoolantProperties::prandtl_number_celsius,
             py::arg("T_C"), "Get Prandtl number at T (Celsius)")
        .def("get_coolant_name", &CoolantProperties::get_coolant_name)
        .def_static("helium", &CoolantProperties::helium)
        .def_static("water", &CoolantProperties::water)
        .def_static("liquid_metal", &CoolantProperties::liquid_metal);
    
    // Expose CoolingChannelResult struct
    py::class_<CoolingChannelResult>(m, "CoolingChannelResult")
        .def(py::init<>())
        .def_readwrite("heat_transfer_coefficient", &CoolingChannelResult::heat_transfer_coefficient)
        .def_readwrite("reynolds_number", &CoolingChannelResult::reynolds_number)
        .def_readwrite("nusselt_number", &CoolingChannelResult::nusselt_number)
        .def_readwrite("pressure_drop", &CoolingChannelResult::pressure_drop)
        .def_readwrite("pumping_power", &CoolingChannelResult::pumping_power)
        .def_readwrite("mass_flow_rate", &CoolingChannelResult::mass_flow_rate)
        .def_readwrite("friction_factor", &CoolingChannelResult::friction_factor)
        .def_readwrite("coolant_temperature_rise", &CoolingChannelResult::coolant_temperature_rise)
        .def_readwrite("is_turbulent", &CoolingChannelResult::is_turbulent);
    
    // Expose CoolingChannel class
    py::class_<CoolingChannel>(m, "CoolingChannel")
        .def(py::init<double, double, double, const CoolantProperties&, int>(),
             py::arg("diameter"), py::arg("spacing"), py::arg("length"),
             py::arg("coolant"), py::arg("num_channels") = 1,
             "Constructor")
        .def("set_flow_velocity", &CoolingChannel::set_flow_velocity,
             py::arg("velocity"), "Set flow velocity in m/s")
        .def("set_mass_flow_rate", &CoolingChannel::set_mass_flow_rate,
             py::arg("mass_flow"), "Set mass flow rate per channel in kg/s")
        .def("set_surface_roughness", &CoolingChannel::set_surface_roughness,
             py::arg("roughness"), "Set surface roughness in meters")
        .def("analyze", &CoolingChannel::analyze,
             py::arg("T_coolant"), py::arg("heat_flux") = 0.0,
             "Analyze cooling channel")
        .def("get_heat_transfer_coefficient", &CoolingChannel::get_heat_transfer_coefficient,
             py::arg("T_coolant"), "Get heat transfer coefficient")
        .def("get_pressure_drop", &CoolingChannel::get_pressure_drop,
             py::arg("T_coolant"), "Get pressure drop")
        .def("get_pumping_power", &CoolingChannel::get_pumping_power,
             py::arg("T_coolant"), "Get pumping power")
        .def("get_diameter", &CoolingChannel::get_diameter)
        .def("get_spacing", &CoolingChannel::get_spacing)
        .def("get_length", &CoolingChannel::get_length)
        .def("get_num_channels", &CoolingChannel::get_num_channels)
        .def("get_flow_velocity", &CoolingChannel::get_flow_velocity)
        .def("get_mass_flow_rate", &CoolingChannel::get_mass_flow_rate)
        .def("get_coolant", &CoolingChannel::get_coolant)
        .def("set_diameter", &CoolingChannel::set_diameter)
        .def("set_spacing", &CoolingChannel::set_spacing)
        .def("set_length", &CoolingChannel::set_length)
        .def("set_num_channels", &CoolingChannel::set_num_channels);                    
}