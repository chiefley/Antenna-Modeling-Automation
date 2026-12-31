# 100 ft doublet with 75 ft of 450-ohm open-wire feeder

Exploratory calculation, 2026-12-30. Compares a home-built open-wire line to the existing 275-ohm nominal DXE-LL300 example without rerunning or changing the antenna solution.

## Antenna and feedline assumptions

- Identical 100 ft horizontal doublet at 75 ft AGL, source impedances from the NEC-5 641-segment coated-wire model in `../doublet-100ft-twinlead`. The original `results.csv` is reproduced unchanged as `reference-275ohm-results.csv` for a self-contained experiment.
- 75 ft open-wire line, nominal 450 ohms, dry, isolated, balanced, with negligible spacer contribution. Ideal 1:1 balun. No common-mode, balun, tuner, coax, antenna conductor or installation losses.
- The Wireman #532, 18 AWG, 19-strand 40% copper-clad steel, conductor OD 0.0445 in, jacket OD 0.090 in. HDPE relative permittivity assumed 2.3 and loss tangent assumed 0.0002. Actual material parameters, cladding thickness, AC resistance and strand current distribution are unknown.
- Estimated RF resistance uses the strong-skin-effect surface impedance of an equivalent smooth round conductor with the stated envelope diameter. Two scenarios: copper conductivity (58 MS/m, optimistic) and 40% of copper conductivity (23.2 MS/m, sensitivity case, not a verified RF property or guaranteed upper bound). No extra strand or proximity loss multiplier has been assumed.

## Quasi-TEM model

For conductor radius a, jacket radius b, relative permittivity er and center spacing D, set A=acosh(D/(2a)) and p=(1-1/er)*ln(b/a). The jacket changes the electric potential coefficient, approximately, by p; external inductance is unchanged. Then L=mu0*A/pi and C=pi*eps0/(A-p). Solve sqrt(L/C)=450 for D, which gives 29.566 mm (1.164 in) center-to-center and ideal phase velocity factor 0.94836. L=1.5828 uH/m and C=7.8161 pF/m. The approximation assumes b is small relative to D. Only about 8.6% of electric field energy is estimated to be in HDPE. The spacing is not a measured value and real spacers can change Z0 and VF.

The differential conductor resistance per metre of both wires is Rs/(pi*a), where Rs=sqrt(pi*f*mu0/sigma). Include equal inductive skin reactance. G=omega*C*tan_delta*[ln(b/a)/er/(A-p)]. Derive complex propagation constant and characteristic impedance from the RLGC telegrapher equations, then transform the NEC load using the ABCD matrix. The matched loss is 20*log10(exp(Re(gamma)*length)); actual loss is 10*log10(Pin/Pload) under the given mismatch, not an SWR-only correction. Because the prior DXE example used manufacturer attenuation and an approximate real-Z0 model rather than explicit R and G, the comparison is between two different line characterization methods.

## Reproduction and checks

Run `python experiment.py` (standard library only). Outputs `results.csv`. No NEC rerun is needed: the two line models use the same antenna feedpoint data. The script checks conservation of real power for the lossless case, matched-line attenuation, and verifies the lossy ABCD result against independent numerical integration of R|I|^2+G|V|^2 along each line. Loss values are estimates, not measurements. The conductivity scenario is not a quantitative uncertainty interval. Actual results depend particularly on AC wire resistance, wetness, spacer geometry and measured velocity factor.

## Sources

- https://thewireman.com/product/antenna-wire-18-awg-copper-clad-steel-stranded-jacketed/ (manufacturer #532 dimensions and stranding)
- https://generalclad.com/conductivity-of-copper-clad-steel-wire-an-in-depth-analysis/ (DC IACS rating does not establish RF loss)
- https://eprintspublications.npl.co.uk/334/1/des125.pdf (representative PE dielectric properties; not a characterization of this specific jacket)
- ../doublet-100ft-twinlead/README.md (reference antenna and DXE line methodology)
