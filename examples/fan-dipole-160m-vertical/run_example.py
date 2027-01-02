"""Model the Site B radial return and a 75 ft common-mode fan feed in NEC-5."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import json
import math
from pathlib import Path
import re
from tempfile import mkdtemp

from src.circuits import OpenWireLine, swr, terminal_current_rms, terminal_voltage_rms
from src.nec import run
from src.nec.model import Geometry, Ground, Load, Model, Output, PatternGrid, VoltageSource, feet, inches, segments_for
from src.nec.patterns import azimuth_cut, elevation_cut, sampled_peak, upper_hemisphere_fraction


HERE = Path(__file__).resolve().parent
REFERENCE = HERE.parent / "fan-dipole-80-40-20/fan-80-40-20-6in-tl-tuned.nec"
CENTER = 1_830_000
FREQUENCIES = tuple(range(1_800_000, 2_000_001, 5_000))
COPPER = 5.8e7
DEPTH = inches(3)
LINE = OpenWireLine.for_impedance(
    450, conductor_radius_m=inches(.0445)/2, jacket_radius_m=inches(.090)/2,
    relative_permittivity=2.3, conductivity_s_per_m=COPPER, loss_tangent=.0002,
)


def reference_dimensions():
    wires = [line.split() for line in REFERENCE.read_text().splitlines() if line.startswith("GW ")]
    result = []
    for i, core in enumerate(wires[:3]):
        ends = wires[3 + 2*i:5 + 2*i]
        south, north = (tuple(map(float, wire[6:9])) for wire in ends)
        assert south[1] == -north[1] and south[2] == north[2] == float(core[5])
        result.append((north[1], north[2], float(core[9])))
    return result


def build(mesh, radial_z, frequencies, output):
    geometry = Geometry()
    groups = {}
    loads = []

    def wire(group, start, end, radius=.001, *, segments=None, copper=False):
        distance = math.dist(start, end)
        count = segments_for(distance, mesh) if segments is None else segments
        item = geometry.add_wire(start, end, radius_m=radius, segments=count)
        groups.setdefault(group, []).append(item.tag)
        if copper:
            loads.append(Load.conductivity(item, COPPER))
        return item

    bands = reference_dimensions()
    height = bands[0][1]
    half_spacing = LINE.spacing_m / 2
    bond_z = .10
    return_z = .0254
    plate = (0, 0, radial_z)
    interface = (0, 0, 0)
    negative = (0, 0, return_z)
    positive = (0, 0, bond_z)
    feed = wire("source", negative, positive, segments=1)
    for side, sign in (("south", -1), ("north", 1)):
        x = sign * half_spacing
        low = (x, 0, bond_z)
        top = (x, 0, height)
        wire("bond", positive, low, segments=1)
        vertical = wire(f"vertical_{side}", low, top, LINE.conductor_radius_m, copper=True)
        bus_top = (x, sign*bond_z, height)
        lead = wire("upper_leads", top, bus_top, LINE.conductor_radius_m, segments=1, copper=True)
        assert math.isclose(math.dist(vertical.start, vertical.end) + math.dist(lead.start, lead.end),
                            feet(75))
        last = bus_top
        for band, (half, z, radius) in zip((80, 40, 20), bands):
            bus = (x, sign*bond_z, z)
            if last != bus:
                wire("upper_bus", last, bus, LINE.conductor_radius_m, copper=True)
            last = bus
            # A short horizontal terminal lead replaces an equal length of the straight arm.
            # The complete arm stays horizontal, with exactly the original tip and length.
            inner_y = (bond_z**2 + x**2) / (2*bond_z)
            inner = (0, sign*inner_y, z)
            terminal = wire(f"fan_{band}", bus, inner, radius, segments=1)
            arm = wire(f"fan_{band}", inner, (0, sign*half, z), radius)
            assert math.isclose(math.dist(terminal.start, terminal.end) + math.dist(arm.start, arm.end), half)

    rod_tip = (0, 0, -feet(8))
    rod_radius = inches(5/8)/2
    wire("return_riser", negative, interface, segments=1)
    if radial_z < 0:
        wire("rod", interface, plate, rod_radius, segments=1, copper=True)
        wire("rod", plate, rod_tip, rod_radius, copper=True)
    else:
        assert plate == negative
        wire("rod", interface, rod_tip, rod_radius, copper=True)
    for index in range(8):
        phi = index * math.tau / 8
        tip = (feet(66)*math.cos(phi), feet(66)*math.sin(phi), radial_z)
        wire("radials", plate, tip, inches(.0641)/2, copper=True)
    check_tree(geometry)
    model = Model(geometry, (VoltageSource(feed.center()),), frequencies,
                  loads=tuple(loads), ground=Ground(15, .008), output=output,
                  description="Site B 160 m fan vertical; explicit paired feed and radial return")
    return model, groups


def check_tree(geometry):
    nodes = {}
    for w in geometry.wires:
        def root(p):
            while p in nodes:
                p = nodes[p]
            return p
        a, b = root(w.start), root(w.end)
        if a == b:
            raise ValueError("Unexpected wire loop")
        nodes[a] = b
    if len({p for w in geometry.wires for p in (w.start, w.end)}) != len(geometry.wires) + 1:
        raise ValueError("Disconnected wire geometry")


def solve(root, name, mesh, radial_z, freq, output):
    model, groups = build(mesh, radial_z, freq, output)
    path = model.write(root / (name + ".nec"))
    job = run(path, job_root=root, timeout=240,
              expected_frequencies_mhz=[f/1e6 for f in model.frequencies_hz()])
    return job, model, groups


def electrical(result):
    source, = result.sources
    z = source.impedance_ohm
    return dict(mhz=result.frequency_mhz, r_ohm=z.real, x_ohm=z.imag, swr_50=swr(z, 50),
                voltage_100w=terminal_voltage_rms(z, 100), current_100w=terminal_current_rms(z, 100),
                **result.power)


def describe(job, model, groups):
    result, = job.report.calculations
    details = electrical(result)
    details.update(engine=job.engine, version=job.version, job=job.directory.name,
                   segments=sum(w.segments for w in model.geometry.wires))
    by_tag = {}
    for row in result.currents:
        by_tag.setdefault(row.tag, []).append(row)
    if by_tag:
        north = by_tag[groups["vertical_north"][0]]
        south = by_tag[groups["vertical_south"][0]]
        ratio = abs(result.sources[0].current_a)
        details["max_pair_difference_fraction_of_feed"] = max(
            abs(a.current_a-b.current_a)/ratio for a,b in zip(north, south, strict=True))
        details["peak_current_fraction_of_feed"] = {
            group: max(abs(r.current_a) / ratio for tag in tags for r in by_tag[tag])
            for group, tags in groups.items()}
        # These rows use the same upward orientation on both vertical conductors.
        i_n, i_s = north[0].current_a, south[0].current_a
        details["vertical_base_currents_a"] = [[i.real,i.imag] for i in (i_n,i_s)]
    if result.patterns:
        pattern, = result.patterns
        best = sampled_peak(pattern, field_tiebreak=True)
        details["peak_dbi"] = best.gain_db[2]
        details["peak_theta_phi_deg"] = [best.theta_deg,best.phi_deg]
        details["upward_power_fraction"] = upper_hemisphere_fraction(pattern)
        details["peak_polarization"] = dict(sense=best.sense, tilt_deg=best.tilt_deg,
                                            minor_major_ratio=best.axial_ratio)
    return details


def csv_file(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def pattern_data(root, pattern):
    def gain(sample):
        return dict(theta=sample.theta_deg, phi=sample.phi_deg, gain_dbi=sample.gain_db[2],
                    vertical_dbi=sample.gain_db[0], horizontal_dbi=sample.gain_db[1],
                    axial_ratio=sample.axial_ratio, tilt_deg=sample.tilt_deg, sense=sample.sense,
                    e_theta_real=sample.e_theta.real, e_theta_imag=sample.e_theta.imag,
                    e_phi_real=sample.e_phi.real, e_phi_imag=sample.e_phi.imag)

    csv_file(root/"pattern.csv", [gain(row) for row in pattern.samples])
    for az in (0, 90, 180, 270):
        csv_file(root/f"elevation-{az}.csv", [gain(row) for row in elevation_cut(pattern, az)])
    for el in (5, 10, 15, 20):
        csv_file(root/f"azimuth-{el}.csv", [gain(row) for row in azimuth_cut(pattern, el)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--probe", action="store_true", help="run only the main-frequency buried-wire preflight")
    args = parser.parse_args()
    results = HERE/"results"
    results.mkdir(exist_ok=True)
    root = Path(mkdtemp(prefix="probe-" if args.probe else "run-", dir=results))
    print(root, flush=True)
    grid = Output(True, (PatternGrid(0, 0, 91, 360, 1, 1),))
    if args.probe:
        data = describe(*solve(root, "preflight", .4, -DEPTH, CENTER, grid))
        print(json.dumps(data, indent=2), flush=True)
        return
    inputs = [("initial", .45, -DEPTH, CENTER, grid),
              ("refined", .30, -DEPTH, CENTER, grid),
              ("fine", .20, -DEPTH, CENTER, grid),
              ("above-ground-radials", .30, .0254, CENTER, grid),
              ("sweep", .30, -DEPTH, FREQUENCIES, Output())]
    with ThreadPoolExecutor(2) as executor:
        jobs = {v[0]: executor.submit(solve, root, *v) for v in inputs}
        solved = {}
        for name, future in jobs.items():
            solved[name] = future.result()
            print(name, solved[name][0].directory.name, flush=True)

    summary = {name: describe(*solved[name]) for name in solved if name != "sweep"}
    sweep_job = solved["sweep"][0]
    summary["sweep"] = dict(engine=sweep_job.engine, version=sweep_job.version, job=sweep_job.directory.name)
    csv_file(root/"impedance.csv", [electrical(row) for row in sweep_job.report.calculations])
    for name in ("initial", "refined", "fine", "above-ground-radials"):
        job, model, groups = solved[name]
        pattern = job.report.calculations[0].patterns[0]
        summary[name]["physical_groups"] = groups
        warnings = re.findall(r"^.*\bWARNING\b.*$", (job.directory/"result.out").read_text(), re.M | re.I)
        summary[name]["warnings"] = warnings
        if name == "refined":
            pattern_data(root, pattern)
            names = {tag: group for group, tags in groups.items() for tag in tags}
            csv_file(root/"currents.csv", [dict(group=names[r.tag], tag=r.tag, segment=r.segment,
                     x_lambda=r.center_wavelengths[0], y_lambda=r.center_wavelengths[1],
                     z_lambda=r.center_wavelengths[2], real_a=r.current_a.real, imag_a=r.current_a.imag)
                     for r in job.report.calculations[0].currents])
    (root/"summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
