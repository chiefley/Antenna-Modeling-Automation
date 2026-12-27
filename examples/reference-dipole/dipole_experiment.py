"""Scratch experiment for a single wire dipole over Sommerfeld ground."""

import csv
import json
import math
import re
import subprocess
from pathlib import Path

ENGINE_DIR = Path(r"C:\4nec2\exe")
LAB = Path(__file__).resolve().parent
FEET_TO_METRES = 0.3048
FREQUENCY_MHZ = 7.05
DIAMETER_MM = 2.0
EPS_R = 13
CONDUCTIVITY_S_M = 0.005
NUMBER = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[EeDd][+-]?\d+)?"


def make_deck(length_ft, height_ft, segments):
    half_length = length_ft * FEET_TO_METRES / 2
    height = height_ft * FEET_TO_METRES
    radius = DIAMETER_MM / 2000
    feed = (segments + 1) // 2
    return (
        f"CM {length_ft:g} ft center-fed PEC dipole at {height_ft:g} ft\n"
        "CM SI geometry: x east, y north, z up\n"
        "CE\n"
        f"GW 1 {segments} 0 {-half_length:.6f} {height:.6f} 0 {half_length:.6f} {height:.6f} {radius:.6f}\n"
        "GE 1\n"
        f"GN 2 0 0 0 {EPS_R:g} {CONDUCTIVITY_S_M:g}\n"
        f"EX 0 1 {feed} 0 1 0\n"
        f"FR 0 1 0 0 {FREQUENCY_MHZ:g} 0\n"
        "RP 0 91 360 1000 0 0 1 1\n"
        "EN\n"
    )


def numbers(line):
    return [float(token.replace("D", "E")) for token in re.findall(NUMBER, line)]


def parse_report(report, feed):
    for marker in ("FAULTY DATA CARD", "GEOMETRY DATA CARD ERROR", "ERROR OPENING"):
        if marker in report.upper():
            raise ValueError(marker)
    if "SOMMERFELD SOLUTION" not in report or "RUN TIME" not in report:
        raise ValueError("Missing ground or completion record")
    frequency, = re.findall(rf"FREQUENCY\s*=\s*({NUMBER})\s+MHZ", report)
    if not math.isclose(float(frequency), FREQUENCY_MHZ):
        raise ValueError(f"Wrong frequency: {frequency}")

    feed_table = report.split("ANTENNA INPUT PARAMETERS", 1)[1].split(
        "CURRENTS AND LOCATION", 1
    )[0]
    row, = (
        numbers(line) for line in feed_table.splitlines()
        if re.match(rf"^\s*1\s+{feed}\s", line)
    )
    if len(row) != 11:
        raise ValueError("Unexpected source row")
    voltage = complex(*row[2:4])
    current = complex(*row[4:6])
    impedance = complex(*row[6:8])
    if abs(voltage / current - impedance) > 0.002:
        raise ValueError("Impedance disagrees with voltage/current")

    power_table = report.split("POWER BUDGET", 1)[1].split("RADIATION PATTERNS", 1)[0]
    budget = {}
    for key, label in {
        "input_w": "INPUT POWER",
        "radiated_w": "RADIATED POWER",
        "structure_loss_w": "STRUCTURE LOSS",
        "network_loss_w": "NETWORK LOSS",
        "efficiency_pct": "EFFICIENCY",
    }.items():
        value, = re.findall(rf"{label}\s*=\s*({NUMBER})", power_table)
        budget[key] = float(value)
    if not math.isclose(
        budget["input_w"], (voltage * current.conjugate()).real / 2, rel_tol=0.0002
    ):
        raise ValueError("Input power disagrees with peak source phasors")
    if not math.isclose(
        budget["input_w"],
        budget["radiated_w"] + budget["structure_loss_w"] + budget["network_loss_w"],
        rel_tol=0.0002,
    ):
        raise ValueError("Power budget does not balance")

    pattern = {}
    pattern_body = report.split("RADIATION PATTERNS", 1)[1]
    for line in pattern_body.splitlines():
        if not re.match(r"^\s*\d+\.\d+\s+\d+\.\d+\s", line):
            continue
        values = numbers(line)
        if len(values) != 11:
            raise ValueError(f"Unexpected radiation row: {line}")
        theta, phi = values[:2]
        if (theta, phi) in pattern:
            raise ValueError("Duplicate angle sample")
        pattern[theta, phi] = values[2:]
    expected = {(theta, phi) for theta in range(91) for phi in range(360)}
    if pattern.keys() != expected:
        raise ValueError(f"Incomplete or unexpected angular grid: {len(pattern)} rows")
    return impedance, budget, pattern


def run_case(name, length_ft, height_ft, segments, engine):
    case = LAB / name
    case.mkdir()
    deck_file = case / f"{name}.nec"
    report_file = case / f"{name}.out"
    deck_file.write_text(make_deck(length_ft, height_ft, segments), encoding="ascii")
    engine_run = subprocess.run(
        [str(ENGINE_DIR / engine)], input=f"{deck_file.name}\n{report_file.name}\n",
        text=True, cwd=case, capture_output=True, timeout=60,
    )
    (case / "console.txt").write_text(engine_run.stdout + engine_run.stderr, encoding="ascii")
    engine_run.check_returncode()
    if "ERROR OPENING" in engine_run.stdout.upper():
        raise ValueError("Engine reported failure to open a file")
    impedance, budget, pattern = parse_report(
        report_file.read_text(encoding="ascii"), (segments + 1) // 2
    )
    with (case / "pattern.csv").open("w", newline="", encoding="ascii") as file:
        writer = csv.writer(file)
        writer.writerow(("theta_deg", "azimuth_deg", "elevation_deg", "vertical_dbi",
                         "horizontal_dbi", "total_dbi", "axial_ratio", "tilt_deg",
                         "e_theta_mag", "e_theta_phase_deg", "e_phi_mag", "e_phi_phase_deg"))
        for (theta, phi), sample in sorted(pattern.items()):
            writer.writerow((theta, phi, 90 - theta, *sample))
    cuts = {
        "broadside_elevation.csv": (
            ("elevation_deg", "east_dbi", "west_dbi"),
            [(e, pattern[90-e, 0][2], pattern[90-e, 180][2]) for e in range(91)],
        ),
        "azimuth_at_20deg.csv": (
            ("azimuth_deg", "total_dbi"),
            [(az, pattern[70, az][2]) for az in range(360)],
        ),
    }
    for filename, (header, rows) in cuts.items():
        with (case / filename).open("w", newline="", encoding="ascii") as file:
            writer = csv.writer(file)
            writer.writerow(header)
            writer.writerows(rows)

    # Use the higher precision field amplitudes to disambiguate the rounded dB peak.
    field_power = lambda sample: sample[5]**2 + sample[7]**2
    theta, phi = max(pattern, key=lambda angles: field_power(pattern[angles]))
    peak = pattern[theta, phi][2]
    if peak != max(sample[2] for sample in pattern.values()):
        raise ValueError("Field-derived peak disagrees with the printed gain grid")
    if abs(pattern[theta, 0][2] - pattern[theta, 180][2]) > 0.01:
        raise ValueError("Unexpected east/west asymmetry")
    # Integrate accepted-power gain on the upper hemisphere. Trapezoid in theta,
    # periodic rectangle rule in phi; 1/(4*pi) converts gain integral to fraction.
    rad = math.radians(1)
    upper_fraction = sum(
        (0.5 if t in (0, 90) else 1) * math.sin(math.radians(t))
        * 10**(sample[2] / 10)
        for (t, _), sample in pattern.items()
    ) * rad**2 / (4 * math.pi)
    summary = {
        "engine": engine, "segments": segments, "height_ft": height_ft, "length_ft": length_ft,
        "impedance_ohms": [impedance.real, impedance.imag], **budget,
        "peak_total_dbi": peak,
        "peak_elevation_deg": 90-theta,
        "peak_azimuth_deg": phi,
        "broadside_elevation_dbi": {e: pattern[90-e, 0][2]
                                    for e in (0, 5, 10, 20, 30, 40, 45, 50, 60, 75, 90)},
        "azimuth_at_20deg_dbi": {az: pattern[70, az][2] for az in range(0, 360, 30)},
        "upper_space_wave_power_fraction": upper_fraction,
    }
    return summary, pattern


if __name__ == "__main__":
    cases = [
        ("segments21", 66, 75, 21, "nec2dxs500.exe"),
        ("reference", 66, 75, 41, "nec2dxs500.exe"),
        ("segments81", 66, 75, 81, "nec2dxs500.exe"),
        ("lower_height", 66, 50, 41, "nec2dxs500.exe"),
        ("reference_xs1500", 66, 75, 41, "nec2dxs1K5.exe"),
    ]
    results, grids = {}, {}
    for name, *parameters in cases:
        results[name], grids[name] = run_case(name, *parameters)
    if grids["reference"] != grids["reference_xs1500"]:
        raise ValueError("Reference engines gave different pattern samples")
    for name in ("segments21", "segments81"):
        differences = [abs(row[2] - grids["reference"][angles][2])
                       for angles, row in grids[name].items()
                       if angles[0] < 90 and grids["reference"][angles][2] >= -40]
        results[name]["max_abs_gain_delta_dbi_above_minus40"] = round(max(differences), 3)
    summary_text = json.dumps(results, indent=2)
    (LAB / "summary.json").write_text(summary_text + "\n", encoding="ascii")
    print(summary_text)
