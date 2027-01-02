"""Compare straight and span-limited 160 m fan verticals."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from importlib import import_module
from itertools import product
import json
import math
from pathlib import Path
from tempfile import mkdtemp

from src.nec import run
from src.nec.model import Geometry, Output, PatternGrid, feet, segments_for
from src.nec.patterns import compare_patterns, compass_angles, elevation_cut, maximum_gain_difference


PARENT = "examples.fan-dipole-160m-vertical"
vertical = import_module(PARENT + ".run_example")
plot = import_module(PARENT + ".plot_results").plot
HERE = Path(__file__).resolve().parent
NEC2 = Path(r"C:\4nec2\exe\nec2dxs1K5.exe")
GRID = Output(True, (PatternGrid(0, 0, 91, 360, 1, 1),))


def build(dropped, ground_return, mesh, frequencies, output):
    radial_z = .0254 if ground_return == "above-no-rod" else -vertical.DEPTH
    model, groups = vertical.build(mesh, radial_z, frequencies, output)
    wires = model.geometry.wires.copy()
    excluded = set()
    if ground_return == "above-no-rod":
        excluded = set(groups.pop("rod") + groups.pop("return_riser"))
    elif ground_return == "buried-no-rod":
        # Keep the electrode's upper section as the radial-plate connection.
        # Remove only the rod extension below the plate.
        groups["return_riser"].append(groups["rod"][0])
        excluded.add(groups.pop("rod")[-1])

    if dropped:
        half_span = feet(50)
        max_tag = max(wire.tag for wire in wires)
        overhead = set(groups["fan_80"])
        for i, wire in enumerate(wires.copy()):
            if wire.tag not in overhead or abs(wire.end[1]) <= half_span:
                continue
            bend = (0, math.copysign(half_span, wire.end[1]), wire.end[2])
            drop = abs(wire.end[1]) - half_span
            tip = (bend[0], bend[1], bend[2] - drop)
            wires[i] = replace(wire, end=bend, segments=segments_for(math.dist(wire.start, bend), mesh))
            max_tag += 1
            wires.append(replace(wire, tag=max_tag, start=bend, end=tip,
                                 segments=segments_for(drop, mesh)))
            groups["fan_80"].append(max_tag)
        assert len(groups["fan_80"]) == 6

    geometry = Geometry([wire for wire in wires if wire.tag not in excluded])
    vertical.check_tree(geometry)
    if ground_return == "above-no-rod":
        assert all(min(w.start[2], w.end[2]) > 0 for w in geometry.wires)
    fan80 = sum(math.dist(w.start, w.end) for w in geometry.wires if w.tag in groups["fan_80"])
    assert math.isclose(fan80, feet(133.75))
    return replace(model, geometry=geometry, loads=tuple(
        load for load in model.loads if load.tag not in excluded
    ), description=f"160 m fan vertical, {'100 ft span with drops' if dropped else 'straight'}, "
                   f"{ground_return}"), groups


def solve(root, name, dropped, ground_return, mesh=.30, freq=vertical.CENTER,
          output=GRID, engine="nec5"):
    model, groups = build(dropped, ground_return, mesh, freq, output)
    deck = model.write(root / (name + ".nec"))
    job = run(deck, job_root=root, engine=engine,
              executable=NEC2 if engine == "nec2dxs" else None, timeout=240,
              expected_frequencies_mhz=[f / 1e6 for f in model.frequencies_hz()])
    return job, model, groups


def main():
    results = HERE / "results"
    results.mkdir(exist_ok=True)
    root = Path(mkdtemp(prefix="comparison-", dir=results))
    print(root, flush=True)
    returns = ("buried-with-rod", "buried-no-rod", "above-no-rod")
    jobs = {}
    with ThreadPoolExecutor(2) as pool:
        for ground_return, dropped in product(returns, (False, True)):
            label = ("dropped" if dropped else "straight") + "-" + ground_return
            jobs[label] = pool.submit(solve, root, label, dropped, ground_return)
        jobs["dropped-fine"] = pool.submit(solve, root, "dropped-fine", True, returns[0], .20)
        for dropped in (False, True):
            label = "nec2-" + ("dropped" if dropped else "straight")
            jobs[label] = pool.submit(solve, root, label, dropped, returns[-1], engine="nec2dxs")
        jobs["dropped-sweep"] = pool.submit(
            solve, root, "dropped-sweep", True, returns[0], .30, vertical.FREQUENCIES, Output()
        )
        all_results = {}
        for name, future in jobs.items():
            all_results[name] = future.result()
            print(name, all_results[name][0].directory.name, flush=True)

    central = {name: vertical.describe(*data) for name, data in all_results.items()
               if name != "dropped-sweep"}
    patterns = {name: job.report.calculations[0].patterns[0]
                for name, (job, _, _) in all_results.items() if name != "dropped-sweep"}
    for row in central.values():
        row["peak_az_el_deg"] = compass_angles(*row["peak_theta_phi_deg"])
    for ground_return in returns:
        pairs = compare_patterns(patterns["dropped-" + ground_return],
                                 patterns["straight-" + ground_return], reference_floor_db=-40)
        central["dropped-" + ground_return]["max_abs_gain_change_db_above_reference_floor"] = abs(
            maximum_gain_difference(pairs).delta_db)
    sweep, _, _ = all_results["dropped-sweep"]
    vertical.csv_file(root / "dropped-sweep.csv", [vertical.electrical(r) for r in sweep.report.calculations])
    vertical.pattern_data(root, patterns["dropped-buried-with-rod"])
    curves = []
    for form, azimuth in product(("straight", "dropped"), (0, 90)):
        cut = elevation_cut(patterns[form + "-buried-with-rod"], azimuth)
        curves.append((f"{form} {azimuth} deg", [(90 - s.theta_deg, s.gain_db[2]) for s in cut]))
    plot(root / "elevation-comparison.svg", "160 m antenna at 1.830 MHz", "Elevation (degrees)",
         "Accepted-power gain (dBi)", curves, (0, 15, 30, 45, 60, 75, 90), (-35, -25, -15, -5, 5))
    central["dropped-sweep"] = dict(engine=sweep.engine, version=sweep.version, job=sweep.directory.name)
    (root / "summary.json").write_text(json.dumps(central, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
