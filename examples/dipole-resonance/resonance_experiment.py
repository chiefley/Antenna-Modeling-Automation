"""Scratch experiment: tune one dipole length for zero reactance."""
import csv
import json
import math
import re
import statistics
import subprocess
import time
from pathlib import Path

import reference_experiment as reference

LAB = Path(__file__).resolve().parent
ENGINE = reference.ENGINE_DIR / "nec2dxs500.exe"
HEIGHT = 75
LENGTH_TOL_FT = 0.001
MATERIAL_SHIFT_FT = LENGTH_TOL_FT
FULL_RP = "RP 0 91 360 1000 0 0 1 1"

def solve(case, length_ft, segments, mode="compact"):
    start = time.perf_counter()
    directory = LAB / case
    directory.mkdir(parents=True)
    deck = reference.make_deck(length_ft, HEIGHT, segments)
    execution_card = {"full": FULL_RP, "xq": "XQ", "compact": "PT -1\nXQ"}[mode]
    if mode != "full":
        deck = deck.replace(FULL_RP, execution_card)
    (directory / "model.nec").write_text(deck, encoding="ascii")
    solver_start = time.perf_counter()
    run = subprocess.run([str(ENGINE)], input="model.nec\nresult.out\n", text=True,
                         capture_output=True, cwd=directory, timeout=30, check=True)
    solver_s = time.perf_counter() - solver_start
    (directory / "console.txt").write_text(run.stdout + run.stderr, encoding="ascii")
    report_path = directory / "result.out"
    report = report_path.read_text(encoding="ascii")
    if ("ERROR OPENING" in run.stdout.upper() or
            any(marker not in report for marker in
                ("SOMMERFELD SOLUTION", "RUN TIME", "POWER BUDGET", "ANTENNA INPUT PARAMETERS")) or
            any(marker in report.upper() for marker in ("FAULTY DATA CARD", "GEOMETRY DATA CARD ERROR"))):
        raise ValueError(f"Incomplete or failed report: {case}")
    frequency, = re.findall(rf"FREQUENCY\s*=\s*({reference.NUMBER})\s+MHZ", report)
    if float(frequency) != reference.FREQUENCY_MHZ:
        raise ValueError(f"Wrong frequency: {frequency}")
    feed = (segments + 1) // 2
    feed_table = report.split("ANTENNA INPUT PARAMETERS", 1)[1].split("POWER BUDGET", 1)[0]
    feed_table = feed_table.split("CURRENTS AND LOCATION", 1)[0]
    row, = (reference.numbers(line) for line in feed_table.splitlines()
            if re.match(rf"^\s*1\s+{feed}\s", line))
    if len(row) != 11:
        raise ValueError(f"Unexpected feedpoint row in {case}")
    voltage, current, impedance = complex(*row[2:4]), complex(*row[4:6]), complex(*row[6:8])
    if abs(voltage / current - impedance) > 0.002:
        raise ValueError(f"Feedpoint cross-check failed: {case}")
    return {
        "case": str(case), "length_ft": length_ft, "segments": segments, "mode": mode,
        "resistance_ohm": impedance.real, "reactance_ohm": impedance.imag,
        "abs_reactance_ohm": abs(impedance.imag), "solver_s": solver_s,
        "wall_s": time.perf_counter() - start, "report_bytes": report_path.stat().st_size,
    }

def write_csv(name, rows):
    with (LAB / name).open("w", newline="", encoding="ascii") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def method_summary(rows, elapsed, optimum, interval):
    return {"evaluations": len(rows), "wall_s": elapsed,
            "solver_s": sum(row["solver_s"] for row in rows),
            "best": optimum, "final_interval_ft": interval}

def candidate(path, segments, trace):
    def evaluate(length_ft):
        entry = solve(Path(path) / f"{len(trace) + 1:02d}", length_ft, segments)
        trace.append(entry)
        return entry
    return evaluate

def golden(a, b, evaluate):
    # The sweep supplies a local unimodal bracket for |X|.
    ratio = (math.sqrt(5) - 1) / 2
    c = evaluate(b - ratio * (b - a))
    d = evaluate(a + ratio * (b - a))
    while b - a > LENGTH_TOL_FT:
        if c["abs_reactance_ohm"] <= d["abs_reactance_ohm"]:
            b, d = d["length_ft"], c
            c = evaluate(b - ratio * (b - a))
        else:
            a, c = c["length_ft"], d
            d = evaluate(a + ratio * (b - a))
    return (a, b)

def bisection(left, right, evaluate):
    a, b = left["length_ft"], right["length_ft"]
    fa, fb = left["reactance_ohm"], right["reactance_ohm"]
    if not fa < 0 < fb:
        raise ValueError("Expected a negative-to-positive crossing")
    while b - a > LENGTH_TOL_FT:
        middle = evaluate((a + b) / 2)
        fm = middle["reactance_ohm"]
        if fm == 0:
            return (middle["length_ft"], middle["length_ft"])
        if fm < 0:
            a = middle["length_ft"]
        else:
            b = middle["length_ft"]
    return (a, b)

def parse_pattern(case, segments):
    report = (LAB / case / "result.out").read_text(encoding="ascii")
    _, _, grid = reference.parse_report(report, (segments + 1) // 2)
    theta, phi = max(grid, key=lambda angles: grid[angles][5]**2 + grid[angles][7]**2)
    area = sum((0.5 if t in (0, 90) else 1) * math.sin(math.radians(t))
               * 10**(row[2] / 10) for (t, _), row in grid.items())
    return grid, {
        "peak_dbi": grid[theta, phi][2], "peak_elevation_deg": 90 - theta, "peak_phi_deg": phi,
        "broadside_at_20deg_dbi": grid[70, 0][2],
        "endfire_at_20deg_dbi": grid[70, 90][2],
        "upward_space_wave_fraction": area * math.radians(1)**2 / (4 * math.pi),
    }

def main():
    start = time.perf_counter()
    sweep = [solve(Path("sweep") / f"{i + 1:02d}", 60 + i / 2, 41) for i in range(31)]
    elapsed = time.perf_counter() - start
    write_csv("sweep.csv", sweep)
    best = min(sweep, key=lambda row: row["abs_reactance_ohm"])
    crossings = [(a, b) for a, b in zip(sweep, sweep[1:])
                 if a["reactance_ohm"] < 0 < b["reactance_ohm"]]
    if len(crossings) != 1:
        print(f"Found {len(crossings)} negative-to-positive crossings in 60-75 ft. See sweep.csv.")
        return
    left, right = crossings[0]
    a, b = left["length_ft"], right["length_ft"]
    local_slope = (right["reactance_ohm"] - left["reactance_ohm"]) / (b - a)
    results = {"sweep": method_summary(sweep, elapsed, best, (a, b)),
               "sweep_strictly_increasing": all(x["reactance_ohm"] < y["reactance_ohm"]
                                                for x, y in zip(sweep, sweep[1:])),
               "sweep_linear_crossing_ft": a - left["reactance_ohm"] / local_slope,
               "local_slope_ohm_per_ft": local_slope,
               "length_tolerance_ft": LENGTH_TOL_FT}

    for name in ("golden41", "bisection41"):
        trace = []
        evaluate = candidate(name, 41, trace)
        start = time.perf_counter()
        interval = golden(a, b, evaluate) if name == "golden41" else bisection(left, right, evaluate)
        elapsed = time.perf_counter() - start
        best = min(trace, key=lambda row: row["abs_reactance_ohm"])
        results[name] = method_summary(trace, elapsed, best, interval)
        write_csv(name + ".csv", trace)

    root41 = results["bisection41"]["best"]["length_ft"]
    reevaluated = solve("resonant41_rechecked81", root41, 81)
    results["resonant41_rechecked81"] = reevaluated
    material_x = local_slope * MATERIAL_SHIFT_FT
    results["material_reactance_threshold_ohm"] = material_x
    final_length = root41
    if reevaluated["abs_reactance_ohm"] > material_x:
        trace = []
        evaluate = candidate("bisection81", 81, trace)
        start = time.perf_counter()
        left81, right81 = evaluate(a), evaluate(b)
        interval = bisection(left81, right81, evaluate)
        elapsed = time.perf_counter() - start
        best = min(trace, key=lambda row: row["abs_reactance_ohm"])
        results["bisection81"] = method_summary(trace, elapsed, best, interval)
        final_length = best["length_ft"]
        write_csv("bisection81.csv", trace)
    results["resonant_length_shift_ft"] = final_length - root41

    # Interleave modes to reduce drift across the process-wall-time samples.
    timings = []
    for iteration in range(5):
        modes = ["full", "xq", "compact"]
        for mode in modes[iteration % 3:] + modes[:iteration % 3]:
            timings.append(solve(Path("benchmark") / f"{iteration + 1:02d}_{mode}", 66, 41, mode))
    write_csv("output_benchmark.csv", timings)
    assert {(r["resistance_ohm"], r["reactance_ohm"]) for r in timings} == {(57.8923, -49.9235)}
    results["output_benchmark"] = {
        mode: {"runs": len(rows),
               "median_solver_s": statistics.median(r["solver_s"] for r in rows),
               "report_bytes": rows[0]["report_bytes"]}
        for mode in ("full", "xq", "compact")
        for rows in ([r for r in timings if r["mode"] == mode],)
    }

    full_cases = [("original_66ft_41", 66, 41), ("resonant_41", root41, 41),
                  ("resonant_81", final_length, 81)]
    grids = {}
    for name, length, segments in full_cases:
        case = Path("patterns") / name
        results[name] = solve(case, length, segments, "full")
        grids[name], metrics = parse_pattern(case, segments)
        results[name].update(metrics)
        with (LAB / case / "pattern.csv").open("w", newline="", encoding="ascii") as file:
            writer = csv.writer(file)
            writer.writerow(("theta_deg", "phi_deg", "elevation_deg", "total_dbi"))
            for (theta, phi), row in sorted(grids[name].items()):
                writer.writerow((theta, phi, 90 - theta, row[2]))
    original = grids["original_66ft_41"]
    final = grids["resonant_81"]
    results["max_absolute_pattern_change_above_minus40_dbi"] = max(
        abs(row[2] - final[angle][2]) for angle, row in original.items() if row[2] >= -40
    )
    for key, angles in {
        "elevation": [("elevation_deg", e, 90-e, 0) for e in range(91)],
        "azimuth_at_20": [("phi_deg", p, 70, p % 360) for p in range(361)],
    }.items():
        write_csv(key + ".csv", [
            {label: angle, **{name: grid[theta, phi][2] for name, grid in grids.items()}}
            for label, angle, theta, phi in angles
        ])
    (LAB / "summary.json").write_text(json.dumps(results, indent=2) + "\n", encoding="ascii")
    print(json.dumps(results, indent=2))

if __name__ == "__main__":
    main()
