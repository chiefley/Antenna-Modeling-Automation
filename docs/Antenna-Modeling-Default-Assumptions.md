# Antenna Modeling — Default Assumptions and Constraints

## Purpose and application

This document establishes the starting assumptions for antenna modeling and optimization studies. Use these defaults unless a specific study explicitly overrides them. Record the actual parameters and any deviations in each study's documentation so that results are reproducible.

These assumptions describe available materials, equipment, and environmental conditions. They are not intended to restrict the exploration of alternative antenna configurations or impose design-specific objectives. Additional constraints and common optimization goals may be added as experience accumulates.

## Antenna wire

- The Wireman #531 antenna wire or equivalent.

## Feedlines

| Feedline | Nominal characteristic impedance |
| --- | ---: |
| RG-8X coaxial cable | 50 Ω |
| DX Engineering 300 Ω window line | 300 Ω |
| DX Engineering 450 Ω window line | 450 Ω |
| Home-built open-wire ladder line using The Wireman #532 | 300 Ω |
| Home-built open-wire ladder line using The Wireman #532 | 450 Ω |
| Home-built open-wire ladder line using The Wireman #532 | 600 Ω |

Commercial window line is preferred over home-built ladder line when its losses are acceptably low because of the convenience it offers in construction and installation. No fixed acceptable-loss threshold has yet been established.

When comparing feedlines, consider frequency, length, complex termination impedance, matched and mismatch-related losses, impedance presented to the matching equipment, and peak voltage and current. Use the appropriate physical and electrical parameters for each line; nominal characteristic impedance alone is insufficient.

## Baluns

Available baluns:

- DX Engineering MAX-Core 20, 1:1.
- DX Engineering MAX-Core 20, 4:1.

Use the relevant balun characteristics when evaluating matching configurations, losses, and electrical stresses. Do not assume an ideal balun when its nonideal behavior could meaningfully affect the result.

## Antenna tuners and matching arrangements

- Default tuner: LDG RT-100 remote automatic antenna tuner.
- Alternative tuners: other LDG automatic antenna tuners on hand, originally intended for indoor operation, which may be adapted for installation in suitable outdoor enclosures.
- Remote tuners, baluns, and relay-switched matching and feedline arrangements are permitted.
- The RT-100 matching range is not an absolute constraint on antenna exploration. Alternative matching arrangements may be evaluated when appropriate.

Evaluate compatibility with the actual complex impedance presented to the selected tuner and its applicable power-handling limits.

## Operating conditions

- Transmitter output power: 100 W or less.
- Primary operating mode: CW.
- Use 100 W continuous RF as the default electrical stress case when evaluating component power handling, voltage, current, and dissipation; actual CW duty cycle may be considered separately.

## Ground characteristics

The property has Hiram Till, a clay-rich glacial till. The default ground approximation is the 4NEC2 Pastoral ground preset:

| Parameter | Default |
| --- | ---: |
| Relative permittivity | 17 |
| Conductivity | 0.007 S/m |
| NEC ground model | Sommerfeld–Norton finite ground |

These are modeling assumptions rather than measured RF soil properties. Alternative ground parameters may be evaluated in sensitivity studies.

## Future expansion

- Add property-wide and location-specific physical constraints as they become relevant.
- Add common design objectives and evaluation criteria once established through modeling studies.
- Maintain supporting electrical and physical material parameters separately as needed, including conductor dimensions, insulation, velocity factor, and attenuation.
