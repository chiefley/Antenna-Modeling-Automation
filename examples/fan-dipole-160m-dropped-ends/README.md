# Site B 160 m fan vertical with 100 ft span

This example compares the [straight top-loaded vertical](../fan-dipole-160m-vertical/README.md) with a Site B version that preserves the full 133.75 ft 80 m conductor length. At the same 75 ft height, the wire bends downward at each end of a 100 ft north?south span. Each vertical drop is **16.875 ft** (16 ft 10.5 in), ending at **58.125 ft AGL**. The 40 m and 20 m arms, 75 ft bonded-at-base feed pair, source position and Site B soil (relative permittivity 15, conductivity 0.008 S/m) follow the reference. No lengths or matching components were optimized.

## Matched comparisons at 1.830 MHz

| Return and engine | Straight feedpoint Z | Dropped feedpoint Z | Peak gain, straight / dropped | Upward power, straight / dropped |
| --- | ---: | ---: | ---: | ---: |
| Buried radials with rod, NEC-5 x13 | 45.46 + j213.70 ohms | 42.94 + j205.59 ohms | 0.91 / 0.89 dBi | 39.15% / 38.86% |
| Buried radials with rod extension removed, NEC-5 x13 | 46.14 + j214.41 ohms | 43.60 + j206.30 ohms | 0.85 / 0.82 dBi | 38.60% / 38.29% |
| Radials 1 in AGL, no rod, NEC-5 x13 | 45.44 + j179.24 ohms | 42.87 + j171.24 ohms | 0.85 / 0.83 dBi | 38.56% / 38.31% |
| Same above-ground decks, NEC2DXS Build 2.7 | 29.68 + j87.72 ohms | 27.73 + j81.29 ohms | 2.40 / 2.42 dBi | 55.11% / 55.35% |

With Site B's buried-return model, the drops reduce feedpoint resistance by 2.52 ohms and inductive reactance by 8.11 ohms. The sampled peak stays at 23 degrees elevation. The largest sampled change in total gain was 0.13 dB where the straight model's gain was at least -40 dBi. At 100 W accepted power, the terminal values change from 324.0 V RMS and 1.483 A RMS to 320.5 V RMS and 1.526 A RMS. A finer mesh changes the dropped-case impedance by 0.007 ohm and reproduces its 0.89 dBi peak.

Removing the rod below the buried radial junction while retaining the connection to the plate has little effect on the modeled impedance. Moving the radials up to the source return at 1 in AGL also eliminates the buried lead and changes the modeled feedpoint reactance substantially. These are separate changes. As in the straight baseline, the radial copper is modeled bare because the installed NEC-5 engine rejected the insulation card. The model makes no claim about the value of a physical rod for other RF or electrical functions.

The 41-point sweep of the dropped case with the buried return spans 1.800?2.000 MHz in 5 kHz increments. The reactance remains inductive, from +190.70 to +295.24 ohms. The bare 50-ohm feedpoint SWR ranges from 19.79:1 to 32.44:1.

## Models to open

- [Dropped ends with buried radials and rod](dropped-site-b-nec5.nec). Run this model with NEC-5.
- [Dropped ends with radials 1 inch above ground](dropped-above-ground-nec2.nec) and [matching straight comparison](straight-above-ground-nec2.nec). Both rod-free decks were verified directly with the bundled 1,500-segment NEC2DXS engine. Each contains fewer than 1,000 segments and one 1.830 MHz calculation. For stock 4NEC2, use a NEC2DXS engine with at least that capacity. The front-end GUI was not tested. NEC-2 cannot represent the buried wires, so the rod-free buried case still requires NEC-5. [NEC-2 buried-wire limitations](https://eznec.com/misc/EZNEC_Printable_Manual/7.0/EZW70_User_Manual.pdf#page=91)

The above-ground pair can show how the drops change the model within NEC2DXS. Its absolute impedance, gain, and upward fraction differ substantially from the NEC-5 calculations, even with identical above-ground decks. Use the buried NEC-5 pair for the Site B comparison.

## Reproduce

From the repository root:

```powershell
python -B -m examples.fan-dipole-160m-dropped-ends.run_example
```

[Elevation comparison](results/comparison-050cxup3/elevation-comparison.svg) | [Solver results](results/comparison-050cxup3/summary.json) | [Dropped sweep CSV](results/comparison-050cxup3/dropped-sweep.csv) | [Dropped full pattern CSV](results/comparison-050cxup3/pattern.csv)

The script creates an independent directory for every solve and retains the resolved decks and raw reports.
