# Top-loaded 160 m vertical using an 80/40/20 m fan dipole

This Site B numerical reference drives a bonded pair of vertical feed conductors against a radial return. At 1.830 MHz it gives **45.46 + j213.70 ohms**, **22.05:1** SWR relative to 50 ohms, and **39.15%** of accepted power in the upper-hemisphere space-wave integral. No dimensions or matching components were optimized. The model retains the 133.75 ft horizontal element, which exceeds the specified 100 ft mounting span.

Open the [resolved primary-frequency deck](fan-dipole-160m-vertical.nec) for the geometry, currents, and complete upper-hemisphere pattern. The model uses [Site B's soil estimate](../../deployment-sites/siteB.md) of relative permittivity 15 and conductivity 0.008 S/m in NEC-5's finite Sommerfeld ground.

## Conductors and feed

The [balanced fan reference](../fan-dipole-80-40-20/fan-80-40-20-6in-tl-tuned.nec) supplies all six tip coordinates, wire radius, and conductor lengths. The 80, 40, and 20 m wires remain horizontal at 75, 74.5, and 74 ft, respectively, with unchanged north and south tips and total lengths of 133.7500, 68.9375, and 34.5625 ft. The short horizontal terminal lead at each center replaces an equal length from that arm. The antenna conductors are PEC with 1 mm radius.

The two feed conductors use the 450-ohm open-wire example geometry, approximately 29.57 mm centers and 0.565 mm conductor radius. Each rises from 0.10 m AGL to 75 ft AGL and then has a 0.10 m horizontal terminal lead, for exactly 75 ft of modeled conductor per side before the upper bus. The upward wires have matching segment lengths and boundaries. The south terminal connects conductively to all three south arms and the north terminal to all three north arms. The lower leads meet at a common bond. A single EX voltage source is on the vertical wire between that bond and the return riser. The two upper buses and the tops of the two feed conductors are distinct electrical terminals.

The balanced reference's short TL cards impose differential port connections. The vertical scheme must represent the conductors' common-mode path and radiation, so the deck uses GW wires and conductive junctions throughout. The lower bond is the only direct connection between the two sides. The feeder is modeled as round copper-equivalent conductors for the LD 5 wire loss calculation. Actual Wireman #532 cladding and jacket behavior in common mode remain uncertain. The model does not use the line's differential loss or impedance transformation. [Documented open-wire geometry](../doublet-100ft-openwire-450/README.md)

## Ground return

The negative source terminal connects through a riser to a 5/8 in diameter modeled copper-surface ground rod extending 8 ft below grade. That diameter and surface material are assumptions. The radial plate is represented by a common junction on the rod at 3 in burial depth. Eight 66 ft radials radiate from the junction at 45-degree increments, starting east. Each is modeled as round 14 AWG copper, with a separate wire segment at the air-soil crossing of the rod path. The actual radial plate dimensions, radial azimuths and exact burial depths are unspecified.

The documented radial wire has THHN insulation. This NEC-5 x13 build rejected an insulation-card trial on one radial (`IS 0 27 1 1 3 0 0.0014`) with `RSETIS: NUMBER OF IS COMMANDS EXCEEDS STORAGE ALLOTTED`. The reported baseline therefore uses **bare buried copper as an approximation**. The dielectric jacket and associated changes in coupling and soil loss are unresolved. The above-ground control moves only the radial attachment and radial plane to 1 in AGL at the negative source terminal, with the rod retained. It does not simulate the buried jacket. The engine models explicit buried GW conductors, and the example uses those conductors for the return path. [EZNEC discussion of buried radials and NEC-5](https://eznec.com/misc/EZNEC_Printable_Manual/7.0/EZW70_User_Manual.pdf#page=141)

## Results

| Metric | Buried baseline at 1.830 MHz |
| --- | ---: |
| Feedpoint impedance | 45.461 + j213.70 ohms |
| Feedpoint SWR, 50-ohm reference | 22.05:1 |
| Terminal voltage at 100 W accepted | 324.0 V RMS |
| Terminal current at 100 W accepted | 1.483 A RMS |
| NEC budget, 1 V peak source | 0.47617 mW input, 0.46152 mW radiated, 0.01464 mW wire loss |
| NEC budget efficiency | 96.92% |
| Peak sampled total gain | 0.91 dBi at 23 degrees elevation, south in the selected tied sample |
| Upward space-wave fraction | 39.15% |

The peak sample's reported axial ratio is approximately 0.00001 and its tilt is near zero in NEC's convention. The reported RIGHT sense accompanies nearly linear polarization. The full pattern table preserves the complex theta and phi fields, sense, axial ratio and tilt. The upward-power fraction is distinct from the solver's efficiency budget. The latter does not separately report a soil-loss term in this run.

The 1.800?2.000 MHz sweep used 5 kHz increments. Across those 41 points, resistance was 43.22?60.91 ohms and reactance stayed inductive at +198.62 to +304.66 ohms. The reported terminal quantities use net accepted power and do not represent tuner component stresses.

[Impedance plot](results/run-nof3_53t/impedance.svg) ? [Elevation cuts](results/run-nof3_53t/elevation.svg) ? [Azimuth cuts](results/run-nof3_53t/azimuth.svg)

[Sweep CSV](results/run-nof3_53t/impedance.csv) ? [Complex segment currents](results/run-nof3_53t/currents.csv) ? [Full 32,760-sample pattern](results/run-nof3_53t/pattern.csv) ? [Verification and solver metadata](results/run-nof3_53t/summary.json)

## Verification and limitations

Both vertical currents are tabulated with the same upward orientation. At their first segments the complex currents are each approximately 0.47614 ? j2.25079 mA at 1 V peak. Their maximum pointwise difference is 2.23 parts per million of feed current. This confirms common-mode excitation of the modeled pair. The model geometry is a single endpoint-connected tree, and NEC-5 reported 964 nodes for 963 elements at the baseline mesh. The report had no lines marked WARNING. The first calculation constructs the missing job-local Sommerfeld tables.

Peak segment-current magnitudes, relative to feed current, were about 0.557 on each vertical conductor, 0.365 on the 80 m arms, 0.102 on 40 m, 0.044 on 20 m, 0.038 on an individual radial segment, and 1.99 at a rod segment. These are local magnitudes on a distributed structure. They do not sum to feed current and are not shares of input or radiated power. The CSV retains the complex distributions needed for detailed inspection.

| Case | Nominal mesh (m) | Segments | Feedpoint Z (ohms) | Peak gain (dBi) | Upward fraction |
| --- | ---: | ---: | ---: | ---: | ---: |
| Buried, initial | 0.45 | 649 | 45.460 + j213.67 | 0.91 | 39.13% |
| Buried, baseline | 0.30 | 963 | 45.461 + j213.70 | 0.91 | 39.15% |
| Buried, fine | 0.20 | 1429 | 45.458 + j213.72 | 0.92 | 39.16% |
| Above-ground radials | 0.30 | 963 | 49.403 + j216.88 | 0.57 | 36.15% |

The buried baseline is stable to the tested global segmentation change. Burial and jacket assumptions are a separate source of uncertainty. Environmental conductors, the center post and enclosures, and the rest of the feed system were omitted.

## Reproduce

From the repository root, use the installed [NEC-5 x13 solver](../../docs/NEC-Execution.md):

```powershell
python -B -m examples.fan-dipole-160m-vertical.run_example
python -B -m examples.fan-dipole-160m-vertical.plot_results examples/fan-dipole-160m-vertical/results/<run-folder>
```

The first command prints the new run directory to use for the second. Resolved decks and solver reports are retained for the primary case, both mesh checks, the above-ground control, and the sweep. The model builder and plot script use the Python standard library.
