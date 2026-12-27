"""Two PEC wires, one voltage source and one tunable series reactance."""
import cmath
from concurrent.futures import ThreadPoolExecutor
import csv
import json
import math
from pathlib import Path
import re
import statistics
import subprocess
import time

LAB = Path(__file__).resolve().parent
ENGINE = Path(r"C:\4nec2\exe\nec2dxs500.exe")
FREQ = 7.05e6
OMEGA = 2 * math.pi * FREQ
X_CENTER = 15 * .3048
Y_END = 68.128 * .3048 / 2
Z = 75 * .3048
NUM = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[EeDd][+-]?\d+)?"
TARGETS = [(70, 0), (70, 180)]
ELEVATIONS = (5, 10, 15, 20, 25, 30)
TIMING = 5

def numbers(line):
    return [float(v.replace("D", "E")) for v in re.findall(NUM, line)]

def make_deck(segments, configuration, reactance, full, mirror, gap, rlc):
    a = -X_CENTER if mirror else X_CENTER
    feed = (segments + 1) // 2
    def wire(tag, n, x, y1, y2):
        return f"GW {tag} {n} {x:.6f} {y1:.6f} {Z:.6f} {x:.6f} {y2:.6f} {Z:.6f} 0.001"
    lines = ["CM Two dipoles at 7.05 MHz; x east y north z up", "CE",
             wire(1, segments, a, -Y_END, Y_END)]
    if configuration == "continuous":
        lines.append(wire(2, segments, -a, -Y_END, Y_END))
    elif configuration == "open":
        lines.extend([wire(2, segments//2, -a, -Y_END, -gap/2),
                      wire(3, segments//2, -a, gap/2, Y_END)])
    lines.extend(["GE 1", "GN 2 0 0 0 13 0.005"])
    if configuration == "continuous" and reactance != 0:
        if rlc:
            inductance = reactance / OMEGA if reactance > 0 else 0
            capacitance = -1 / (OMEGA * reactance) if reactance < 0 else 0
            lines.append(f"LD 0 2 {feed} {feed} 0 {inductance:.10g} {capacitance:.10g}")
        else:
            lines.append(f"LD 4 2 {feed} {feed} 0 {reactance:.8f}")
    lines.extend([f"EX 0 1 {feed} 0 1 0", "FR 0 1 0 0 7.05 0",
                  "RP 0 91 360 1000 0 0 1 1" if full else "RP 0 1 2 1000 70 0 0 180",
                  "EN"])
    return "\n".join(lines) + "\n"

def solve(case, segments=41, configuration="continuous", reactance=0,
          full=False, mirror=False, gap=.01, rlc=False):
    start = time.perf_counter()
    directory = LAB / case
    directory.mkdir(parents=True)
    deck = make_deck(segments, configuration, reactance, full, mirror, gap, rlc)
    (directory / "model.nec").write_text(deck, encoding="ascii")
    solver_start = time.perf_counter()
    run = subprocess.run([str(ENGINE)], input="model.nec\nresult.out\n", text=True,
                         cwd=directory, capture_output=True, timeout=90, check=True)
    elapsed = time.perf_counter() - solver_start
    (directory / "console.txt").write_text(run.stdout + run.stderr, encoding="ascii")
    report_file = directory / "result.out"
    report = report_file.read_text(encoding="ascii")
    if any(marker not in report for marker in ("RUN TIME", "SOMMERFELD SOLUTION", "RADIATION PATTERNS")):
        raise ValueError(f"Incomplete report: {case}")
    if any(marker in (report + run.stdout).upper() for marker in
           ("FAULTY DATA CARD", "GEOMETRY DATA CARD ERROR", "ERROR OPENING")):
        raise ValueError(f"Failed run: {case}")
    frequency, = re.findall(rf"FREQUENCY\s*=\s*({NUM})\s+MHZ", report)
    if float(frequency) != 7.05:
        raise ValueError(f"Wrong frequency: {case}")
    feed = (segments + 1) // 2
    feed_table, remainder = report.split("ANTENNA INPUT PARAMETERS", 1)[1].split("CURRENTS AND LOCATION", 1)
    row, = (numbers(line) for line in feed_table.splitlines() if re.match(rf"^\s*1\s+{feed}\s", line))
    voltage, driven, impedance = complex(*row[2:4]), complex(*row[4:6]), complex(*row[6:8])
    if len(row) != 11 or abs(voltage / driven - impedance) > 0.01:
        raise ValueError(f"Source phasors inconsistent: {case}")
    current_table, remainder = remainder.split("POWER BUDGET", 1)
    def current(number, tag):
        entry, = (numbers(line) for line in current_table.splitlines()
                  if re.match(rf"^\s*{number}\s+{tag}\s", line))
        return complex(*entry[6:8])
    if abs(current(feed, 1) - driven) > max(1e-8, 0.00012 * abs(driven)):
        raise ValueError(f"Segment and source currents disagree: {case}")
    parasitic = current(segments+feed, 2) if configuration == "continuous" else None
    ratio = parasitic / driven if parasitic is not None else None
    budget, pattern_table = remainder.split("RADIATION PATTERNS", 1)
    input_power, = re.findall(rf"INPUT POWER\s*=\s*({NUM})", budget)
    structure_loss, = re.findall(rf"STRUCTURE LOSS\s*=\s*({NUM})", budget)
    network_loss, = re.findall(rf"NETWORK LOSS\s*=\s*({NUM})", budget)
    power = (voltage * driven.conjugate()).real / 2
    if (not math.isclose(float(input_power), power, rel_tol=.0002) or
            abs(float(structure_loss)) > 1e-10 or abs(float(network_loss)) > 1e-10):
        raise ValueError(f"Power budget inconsistent: {case}")
    pattern = {}
    for line in pattern_table.splitlines():
        if re.match(r"^\s*\d+\.\d+\s+\d+\.\d+\s", line):
            values = numbers(line)
            if len(values) != 11:
                raise ValueError(f"Unexpected pattern row: {case}: {line}")
            theta, phi = values[:2]
            if (theta, phi) in pattern:
                raise ValueError(f"Duplicate sample: {case}")
            pattern[theta, phi] = values[2:]
    expected = {(t,p) for t in range(91) for p in range(360)} if full else set(TARGETS)
    if pattern.keys() != expected:
        raise ValueError(f"Incomplete or unexpected pattern: {case}")
    def precise_gain(angles):
        sample = pattern[angles]
        return 10 * math.log10((sample[5]**2 + sample[7]**2) / ((376.730313668 / (2*math.pi)) * power))
    for angles in TARGETS:
        if abs(precise_gain(angles) - pattern[angles][2]) > .012:
            raise ValueError(f"Power gain disagrees with field-based gain: {case}")
    east, west = (pattern[angles][2] for angles in TARGETS)
    summary = {"case": str(case), "segments": segments, "configuration": configuration,
               "reactance_ohm": reactance if configuration == "continuous" else None,
               "mirror": mirror, "gap_m": gap if configuration == "open" else None,
               "r_ohm": impedance.real, "x_ohm": impedance.imag,
               "driven_real_a": driven.real, "driven_imag_a": driven.imag,
               "parasitic_real_a": parasitic.real if parasitic is not None else None,
               "parasitic_imag_a": parasitic.imag if parasitic is not None else None,
               "ratio_magnitude": abs(ratio) if ratio is not None else None,
               "ratio_phase_deg": math.degrees(cmath.phase(ratio)) if ratio is not None else None,
               "east_dbi": east, "west_dbi": west, "east_minus_west_db": round(east-west, 2),
               "east_field_dbi": precise_gain(TARGETS[0]), "west_field_dbi": precise_gain(TARGETS[1]),
               "accepted_w": power, "structure_loss_w": float(structure_loss),
               "report_bytes": report_file.stat().st_size, "solver_s": elapsed,
               "wall_s": time.perf_counter() - start}
    if not full:
        return summary, pattern
    theta, phi = max(pattern, key=lambda point: pattern[point][5]**2 + pattern[point][7]**2)
    summary.update(peak_dbi=pattern[theta, phi][2], peak_elevation_deg=90-theta, peak_phi_deg=phi,
                   low_angle_dbi={el: [pattern[90-el, az][2] for az in (0,180)] for el in ELEVATIONS})
    with (directory / "pattern.csv").open("w", newline="", encoding="ascii") as stream:
        writer = csv.writer(stream)
        writer.writerow(("theta_deg", "phi_deg", "elevation_deg", "total_dbi"))
        for (t,p), values in sorted(pattern.items()):
            writer.writerow((t,p,90-t,values[2]))
    return summary, pattern

def write_csv(name, rows):
    with (LAB / (name + ".csv")).open("w", newline="", encoding="ascii") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(dict.fromkeys(key for row in rows for key in row)))
        writer.writeheader()
        writer.writerows(rows)

def compact(name, **options):
    return solve(name, **options)[0]

def optimize(direction, segments, bounds, rows):
    a,b = bounds
    key = direction + "_field_dbi"
    trace = []
    start = time.perf_counter()
    def evaluate(x):
        entry = compact(Path(f"opt_{direction}_{segments}") / f"{len(trace)+1:02d}",
                        segments=segments, reactance=x)
        trace.append(entry)
        return entry
    if a == b:
        # Sweep endpoints are included in the comparison without a redundant solve.
        best = max(rows, key=lambda row: row[key])
    else:
        # A local unimodal bracket was identified by the sampled sweep.
        gr = (math.sqrt(5)-1)/2
        c,d = evaluate(b-gr*(b-a)), evaluate(a+gr*(b-a))
        while b-a > .25:
            if c[key] >= d[key]:
                b,d = d["reactance_ohm"],c
                c = evaluate(b-gr*(b-a))
            else:
                a,c = c["reactance_ohm"],d
                d = evaluate(a+gr*(b-a))
        if b-a > .01:
            evaluate((a+b)/2)
        best = max(trace + rows, key=lambda row: row[key])
        write_csv(f"opt_{direction}_{segments}", trace)
    return {"best": best, "final_interval_ohm": [a,b], "evaluations":len(trace),
            "solver_s":sum(r["solver_s"] for r in trace), "wall_s":time.perf_counter()-start}

def local_max_indices(rows, key):
    return [i for i in range(1,len(rows)-1) if rows[i-1][key] < rows[i][key] > rows[i+1][key]]

def sweep(segments):
    start = time.perf_counter()
    # A complete second sweep checks the selected peaks and keeps the same bounds.
    rows = [compact(Path(f"sweep{segments}") / f"{i:03d}", segments=segments, reactance=x)
            for i,x in enumerate(range(-500,501,10))]
    write_csv(f"sweep{segments}", rows)
    diag = {"wall_s":time.perf_counter()-start, "solver_s":sum(r["solver_s"] for r in rows),
            "evaluations":len(rows), "max_west_minus_east":min(rows,key=lambda r:r["east_minus_west_db"]),
            "max_current_ratio":max(rows,key=lambda r:r["ratio_magnitude"]),
            "min_feed_r":min(rows,key=lambda r:r["r_ohm"]),
            "phase_range_deg":[min(r["ratio_phase_deg"] for r in rows),
                              max(r["ratio_phase_deg"] for r in rows)]}
    opt = {}
    for direction in ("east","west"):
        key = direction+"_field_dbi"
        idxs = local_max_indices(rows,key)
        idx = max(range(len(rows)),key=lambda i:rows[i][key])
        candidates = [(rows[0]["reactance_ohm"],)*2, (rows[-1]["reactance_ohm"],)*2]
        # Optimize every interior local maximum and compare with both endpoints.
        candidates.extend((rows[i-1]["reactance_ohm"],rows[i+1]["reactance_ohm"]) for i in idxs)
        diag[direction+"_sampled_local_maxima"] = [rows[i]["reactance_ohm"] for i in idxs]
        if len(idxs) > 1:
            raise ValueError(f"Multiple sampled peaks for {direction}: {candidates}")
        bounds = candidates[2] if idxs else (rows[idx]["reactance_ohm"],)*2
        opt[direction] = optimize(direction,segments,bounds,rows)
    return diag,opt

def check_equivalence(one, two):
    for key in ("r_ohm","x_ohm","driven_real_a","driven_imag_a",
                "parasitic_real_a","parasitic_imag_a","east_dbi","west_dbi"):
        if one[key] != two[key]:
            raise ValueError(f"{key} mismatch: {one['case']} and {two['case']}")

def main():
    baselines = {}
    for n in (41,81):
        baselines[n] = {}
        for label, kind in (("single","single"),("unloaded","continuous"),("open","open")):
            baselines[n][label] = compact(f"baseline_selective/{n}_{label}", segments=n, configuration=kind)
    checks = {"open_gap": [compact(f"checks/open_{gap:g}", configuration="open", gap=gap)
                           for gap in (.005,.02)],
              "high_reactance": [compact(f"checks/high_{x:+g}",reactance=x)
                                 for x in (-100000,100000)], "load_sign":[]}
    for x in (-100,100):
        fixed = compact(f"checks/ld4_{x:+d}",reactance=x)
        lumped = compact(f"checks/ld0_{x:+d}",reactance=x,rlc=True)
        check_equivalence(fixed,lumped)
        checks["load_sign"].append([fixed,lumped])
    print("Baselines and LD sign check complete.",flush=True)
    sweep41,opt41 = sweep(41)
    print("41-segment sweep and searches complete.",flush=True)
    sweep81,opt81 = sweep(81)
    print("81-segment sweep and searches complete.",flush=True)
    fixed_reeval = {direction:compact(f"checks/recheck_{direction}_on_81", segments=81,
                    reactance=opt41[direction]["best"]["reactance_ohm"]) for direction in ("east","west")}
    # Full patterns on significant configurations, each with a fresh directory.
    tasks = [(n,label,kind,x,mirror) for n,opts in ((41,opt41),(81,opt81))
             for label,kind,x,mirror in (
                 ("single","single",0,False),("unloaded","continuous",0,False),("open","open",0,False),
                 ("east","continuous",opts["east"]["best"]["reactance_ohm"],False),
                 ("west","continuous",opts["west"]["best"]["reactance_ohm"],False))]
    tasks.extend((81,"mirror_"+direction,"continuous",opt81[direction]["best"]["reactance_ohm"],True)
                 for direction in ("east","west"))
    def full_case(task):
        n,label,kind,x,mirror = task
        return (n,label),solve(f"patterns/{n}_{label}",n,kind,x,full=True,mirror=mirror)
    with ThreadPoolExecutor(max_workers=2) as pool:
        full = dict(pool.map(full_case,tasks))
    mirror_check = {}
    for direction in ("east","west"):
        row, grid = full[81,direction]
        mirrored, flipped = full[81,"mirror_"+direction]
        delta = max(abs(values[2]-flipped[theta,(180-phi)%360][2])
                    for (theta,phi),values in grid.items())
        if delta > .011 or row["r_ohm"] != mirrored["r_ohm"] or row["x_ohm"] != mirrored["x_ohm"]:
            raise ValueError(f"Mirror check failed: {direction} {delta}")
        mirror_check[direction] = {"max_gain_difference_dbi":delta, "original":row, "mirrored":mirrored}
    for n,opt in ((41,opt41),(81,opt81)):
        for label in ("single","unloaded","open","east","west"):
            original = baselines[n][label] if label in baselines[n] else opt[label]["best"]
            check_equivalence(original,full[n,label][0])
    benchmark = []
    x = opt41["east"]["best"]["reactance_ohm"]
    for idx in range(TIMING):
        for mode in ([False,True] if idx%2 == 0 else [True,False]):
            row, _ = solve(f"benchmark/{idx+1:02d}_{'full' if mode else 'selective'}",
                           reactance=x,full=mode)
            check_equivalence(row,opt41["east"]["best"])
            benchmark.append(dict(row,mode="full" if mode else "selective"))
    write_csv("output_benchmark",benchmark)
    timings = {}
    for mode in ("full","selective"):
        relevant = [row for row in benchmark if row["mode"] == mode]
        timings[mode] = {"evaluations":len(relevant),
                         "median_solver_s":statistics.median(row["solver_s"] for row in relevant),
                         "report_bytes":relevant[0]["report_bytes"]}
    all_labels = ("single","unloaded","east","west","open")
    for label, az in (("elevation_east",0),("elevation_west",180)):
        write_csv(label,[{"elevation_deg":el,**{c:full[81,c][1][90-el,az][2] for c in all_labels}}
                         for el in range(91)])
    write_csv("azimuth_at_20",[{"phi_deg":p,**{c:full[81,c][1][70,p%360][2] for c in all_labels}}
                             for p in range(361)])
    write_csv("low_angles_81",[{"elevation_deg":el,**{
        c+"_"+direction:full[81,c][1][90-el,az][2]
        for c in all_labels for direction,az in (("east",0),("west",180))}}
        for el in ELEVATIONS])
    summary = {"baselines":baselines,"model_checks":checks,"sweep41":sweep41,"sweep81":sweep81,
               "opt41":opt41,"opt81":opt81,"fixed_reeval_81":fixed_reeval,
               "mirror_check":mirror_check,"benchmark":timings,
               "patterns":{f"{n}_{label}":data[0] for (n,label),data in full.items()}}
    (LAB/"summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="ascii")
    for n, opt in ((41,opt41),(81,opt81)):
        for direction, outcome in opt.items():
            result=outcome["best"]
            print(n,direction,result["reactance_ohm"],result["east_dbi"],result["west_dbi"],
                  outcome["evaluations"],round(outcome["wall_s"],2),flush=True)
    print(timings,flush=True)

if __name__ == "__main__":
    main()
