# 80/40/20 m TL-fed fan dipole

This example demonstrates a three-element fan dipole with **less than 2:1 SWR on all 57 sampled frequencies** in the three CW windows. Open the [resolved NEC deck](fan-80-40-20-6in-tl-tuned.nec) to inspect the model or run it directly.

| Band | Total wire length | CW target | Feedpoint impedance at target | SWR at target | Sampled CW window | Worst sampled SWR |
| --- | ---: | ---: | ---: | ---: | --- | ---: |
| 80 m | 133.7500 ft | 3.550 MHz | 86.19 ? j6.11 ? | 1.74:1 | 3.500?3.600 MHz | 1.94:1 |
| 40 m | 68.9375 ft | 7.050 MHz | 63.27 ? j5.62 ? | 1.29:1 | 7.000?7.100 MHz | 1.88:1 |
| 20 m | 34.5625 ft | 14.050 MHz | 67.43 ? j4.97 ? | 1.36:1 | 14.000?14.070 MHz | 1.55:1 |

Lengths are end to end. Each dipole has two equal halves. SWR is referenced to 50 ? at the antenna terminals. Each window was sampled at 5 kHz increments.

## Model

Three north?south, 1 mm radius perfectly conducting wires are stacked 6 inches apart at 75, 74.5, and 74 ft above ground. The model uses generic Sommerfeld ground with relative permittivity 17 and conductivity 0.007 S/m. The main sections share an aligned 0.1524 m segment grid. An adjustable segment at each tip allows continuous length changes while preserving alignment.

The 80 m center segment carries the single balanced source. One TL card connects it to the 40 m center, and a second connects it directly to the 20 m center. Each TL has 50 ? characteristic impedance and 0.0001 m electrical length to approximate an ideal parallel connection. The physical wire spacing remains 0.1524 m. [Cebik?s common-feed modeling notes](https://antenna2.github.io/cebik/content/amod/amod111.html)

The modeled 80 m window has the least SWR margin. The results apply to this idealized geometry and ground. Wire loss, insulation, balun and feedline behavior, sag, and site effects were outside the model.

## Reproduce

From the repository root with [NEC-5 installed](../../docs/NEC-Execution.md), run:

```powershell
python -B -m examples.fan-dipole.tune_80_40_20
```

The search varied all three lengths and ranked the center-frequency SWRs from worst to best at hundredth-point precision. The preserved [search summary](results/summary.json) includes the 174 sampled candidates and the final CW sweep. The [raw CW report](results/cw-sweep/result.out) was produced with NEC-5 x13. The [finer mesh](results/fine-mesh/result.out) changed center SWRs by at most 0.004. The [equal-voltage feed check](results/equal-voltage/result.out) agreed with the short TL model within 0.0002 SWR at the centers. Fresh runs create separate local result directories.
