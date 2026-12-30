# 100 ft doublet with 75 ft twinlead

Exploratory calculation, 2026-12-30. Not a production tool.

## Model

- Horizontal, north-south 100 ft center-fed doublet at 75 ft AGL; Sommerfeld ground, relative permittivity 13, conductivity 0.005 S/m.
- 14 AWG stranded copper-clad steel, HDPE insulation. Conductor treated as PEC; 0.080 in conductor OD and 0.120 in jacket OD assumed from Wireman 531-like geometry, not measured. Relative permittivity assumed 2.3. Equivalent-radius and series distributed inductance insulation model: a'=a(b/a)^(1-1/epsilon_r), L'=mu0/(2*pi)*ln(a'/a).
- DX Engineering DXE-LL300, 75 physical feet, nominal Z0=275 ohms and VF=0.88; manufacturer dry loss data linearly interpolated, treated as matched attenuation. Ideal balanced line and ideal 1:1 balun. Line loss refers to net power into feedline vs. net power at antenna; excludes balun, coax, tuner, and antenna wire losses.
- One representative frequency per band, 80 through 10 m including 60 m. No whole-band sweep.

## Sources

- https://www.dxengineering.com/parts/dxe-ll300 (275 ohms, VF 0.88)
- https://www.hamfesters.org/main/wp-content/uploads/2017/07/Handy-Ham-Charts.pdf (DXE-LL300-Info-Rev 0; dry attenuation measurements)
- https://thewireman.com/product/antenna-wire-13-awg-copper-clad-steel-stranded-jacketed/ (possible comparable wire geometry, not confirmed as actual wire)
- https://www.fars.k6ya.org/docs/Stearns_K6OIK-Insulated_Wire_Models_Part_1_Lossless_Insulations-QEX-Nov_Dec_2024.pdf (equivalent wire method)

## Reproduction and verification

`experiment.py` generates numerical decks, executes the local NEC5CL_x13 64-bit solver and parses the source impedance; it then transforms impedance and calculates dissipative loss using the lossy transmission-line ABCD matrix. Run with Python 3. The script points to the solver at `C:\NEC5CL_x13\NEC5CL_x13_executable\NEC5CL_x13.exe`; adjust `engine` if the installation changes. No solver binaries are distributed here.

The usual NEC2DXS executable failed with Windows error 623 (illegal system DLL relocation) in the chat environment. NEC5 was used instead. The preserved `reference.nec` and `ref.out` give NEC5 results for the 66 ft reference dipole, 58.10 - j53.14 ohms, versus NEC2DXS 57.89 - j49.92 ohms. The two algorithms are comparable but not identical.

The final `results.csv` uses 641-segment coated-wire runs; `conv_pct` is the relative complex-impedance change from 321 to 641 segments. Max observed difference is about 2.2% (10 m). Bare-wire comparison columns use 161 segments. The preserved cases contain resolved decks, solver reports, and console output; coated 161-segment cases are from the first pass. Temporary Sommerfeld tables and initial failed launch files are not included. Rerunning the script may regenerate solver-local intermediates.

`R`, `X`: antenna feedpoint ohms; `Rbal`, `Xbal`: balun-end ohms; `matched`: matched loss dB; `loss`: actual line loss dB; `delivered_pct`: net power delivered in percent; `SWR`: antenna-end SWR referenced to 275 ohms. The model is an estimate; actual insulation geometry, feedline condition and routing are not measured.
