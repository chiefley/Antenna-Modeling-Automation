# Transmission-line and RF circuit tools

The standard-library tools in `src.circuits` use frequency in Hz, length in meters, impedance in ohms, net real power in watts, and RMS terminal voltage and current. Supply antenna feedpoint impedance from measurements, an archived report, or any other source.

## Uniform lines

- `TransmissionLine(frequency_hz, gamma_per_m, characteristic_impedance_ohm)` takes a complex propagation constant α + jβ in Np/m and rad/m, and a real or complex characteristic impedance. The forward-wave convention is exp(−γx) with exp(jωt).
- `TransmissionLine.from_rlgc(frequency_hz, r_ohm_per_m=..., l_h_per_m=..., g_s_per_m=..., c_f_per_m=...)` computes γ = √(ZY) and Zc = √(Z/Y), where Z = R + jωL and Y = G + jωC. Supply the distributed values at each requested frequency, including any effective inductance in L. R and G may be zero. L and C must be positive.
- `line.input_impedance(load_ohm, length_m)` transforms a finite passive load, including a short or a purely reactive load. `line.evaluate(load_ohm, length_m)` also computes power quantities and requires positive load resistance.
- A `LineResult` contains `input_impedance_ohm`, `matched_attenuation_db`, `dissipative_loss_db`, and `delivered_fraction`. Line properties also provide `phase_velocity_m_per_s` and `velocity_factor` for a positive phase constant.

Matched attenuation is 20 log10(e) × α × length. It describes forward-wave attenuation and equals the dissipative loss when the line is terminated in its characteristic impedance. The line calculation uses the ABCD voltage and current relations to compute actual dissipative loss as 10 log10(P_in/P_load). Here P_in and P_load are net real powers at the two ends, and the delivered fraction is P_load/P_in. A mismatch changes the voltage and current distribution used in that calculation. Terminal SWR is a separate quantity referenced to a specified real impedance.

The tools raise `ValueError` for invalid physical parameters, active loads, and requests outside a tabulated frequency range. They model an isolated uniform line with a single propagation mode and no radiation or common-mode coupling.

## Commercial windowline and an ideal balun

`TabulatedLine(nominal_impedance_ohm, velocity_factor, attenuation_table)` takes increasing (Hz, dB/m) pairs. `at_frequency(hz)` interpolates attenuation linearly in frequency, including both endpoints. Outside the table it raises `ValueError`. The nominal characteristic impedance is treated as real. The supplied nominal impedance, attenuation and velocity factor do not uniquely characterize the physical RLGC of the product.

```python
from src.circuits import (
    TabulatedLine, ideal_transformer_impedance, swr,
    terminal_current_rms, terminal_voltage_rms,
)

# Two dry DXE-LL300 data points, from the historical windowline example.
windowline = TabulatedLine(275, 0.88, ((6e6, 0.437 / 30.48), (8e6, 0.459 / 30.48)))
antenna_z = 344.61 + 1026.4j
result = windowline.at_frequency(7.05e6).evaluate(antenna_z, 22.86)
tuner_z = ideal_transformer_impedance(result.input_impedance_ohm, impedance_ratio=4)
print(tuner_z, swr(tuner_z, 50))
print(terminal_voltage_rms(tuner_z, 100), terminal_current_rms(tuner_z, 100))
print(result.dissipative_loss_db, 100 * result.delivered_fraction)
```

The ideal transformer ratio is Z_load/Z_seen. A 4:1 impedance ratio corresponds to a 2:1 load-side to observed-side turns ratio. The ideal transformer conserves net real power. Terminal voltage is |Z|√(P/Re(Z)) and terminal current is √(P/Re(Z)). These describe quantities at the selected ports. Internal tuner and balun component stresses require a circuit model. `reflection_coefficient(z, reference_ohm)` returns the complex voltage reflection coefficient referenced to a positive real impedance. `swr(z, reference_ohm)` returns infinity when Re(Z) = 0.

## Home-built open-wire line

```python
from src.circuits import OpenWireLine

feeder = OpenWireLine.for_impedance(
    nominal_impedance_ohm=450,
    conductor_radius_m=0.0445 * 0.0254 / 2,
    jacket_radius_m=0.090 * 0.0254 / 2,
    relative_permittivity=2.3,
    conductivity_s_per_m=5.8e7,
    loss_tangent=0.0002,
)
print(feeder.spacing_m, feeder.lossless_velocity_factor)
line = feeder.at_frequency(7.05e6)
print(line.characteristic_impedance_ohm, line.velocity_factor)
print(line.evaluate(344.61 + 1026.4j, 22.86))
```

Use `OpenWireLine(..., spacing_m=...)` when physical spacing is known. The geometry yields `external_inductance_h_per_m`, `capacitance_f_per_m`, `nominal_impedance_ohm`, `lossless_velocity_factor` and `dielectric_energy_fraction`. The lossless impedance and velocity factor use the external inductance and approximate jacket-corrected capacitance. The spacing solver inverts that same impedance expression. A bare wire uses equal conductor and jacket radii.

The approximation assumes well-separated round conductors with circular concentric jackets. It estimates the fraction of electric field energy in the jackets and uses it to compute G = ωC × loss tangent × fraction. Strong skin effect gives the two smooth conductors a combined series resistance R. The equal reactive term in the surface impedance adds R/ω to the distributed inductance. `rlgc(hz)` returns the resulting (R, L, G, C) per meter. `at_frequency(hz)` uses those parameters to account for both conductor and dielectric loss.

The homogeneous smooth-wire approximation leaves copper-clad steel layering, stranding and proximity effects unresolved. Jacket permittivity and loss tangent are material assumptions. Spacers, nearby objects, moisture and installation geometry can change impedance, velocity factor and loss. The 58 MS/m and 23.2 MS/m values used in the historical studies are assumed effective conductivities for sensitivity studies. They are neither measured RF properties nor uncertainty bounds.

## Verification

```powershell
python -B -m unittest discover -s tests -v
```

The circuit tests run without NEC. They independently integrate the lossy telegrapher equations and distributed dissipation, and compare against the closed-form transformation and power balance. Regression tests use archived antenna impedances and line results for nine bands of 275-ohm windowline, nine bands of 450-ohm open wire at both assumed conductivities, and multiple archived system configurations with 1:1 and 4:1 ideal baluns.
