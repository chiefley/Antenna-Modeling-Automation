"""Tune a six-inch, three-wire TL-fed fan with aligned NEC segments."""

import argparse
from dataclasses import replace
from itertools import product
import json
import math
from pathlib import Path
from tempfile import mkdtemp

from src.circuits import swr
from src.nec import run
from src.nec.model import Geometry, Ground, Model, VoltageSource, feet, inches, mhz
from src.optimization import evaluate_candidates



EXAMPLE = Path(__file__).resolve().parent
PITCH_M = inches(6)
TARGETS = (3.550, 7.050, 14.050)
WINDOWS = ((3500, 3600), (7000, 7100), (14000, 14070))
SEED_FT = (133.75, 69.0, 33.3)


def aligned_model(lengths_ft, frequencies=TARGETS, pitch=inches(6)):
    geometry = Geometry()
    tips = []
    ports = []
    for index, length_ft in enumerate(lengths_ft):
        length = feet(length_ft)
        z = feet(75) - index * PITCH_M
        # Largest odd core that leaves at least half a pitch for each tip.
        count = 2 * math.floor((length / pitch - 2) / 2) + 1
        core_half = count * pitch / 2
        wire = geometry.add_wire((0, -core_half, z), (0, core_half, z),
                                 radius_m=.001, segments=count)
        ports.append(wire.center())
        tips.extend(((wire.start, (0, -length / 2, z)),
                     (wire.end, (0, length / 2, z))))
    for start, end in tips:
        assert pitch / 2 - 1e-10 <= math.dist(start, end) <= 1.5 * pitch + 1e-10
        geometry.add_wire(start, end, radius_m=.001, segments=1)
    model = Model(geometry, (VoltageSource(ports[0]),), tuple(map(mhz, frequencies)),
                  ground=Ground(17, .007),
                  description="80/40/20 m, six-inch stack, " + "/".join(map(str, lengths_ft)) + " ft")
    return model, ports


def feed_deck(model, ports, *, equal=False):
    if equal:
        sources = tuple(VoltageSource(port) for port in ports)
        return replace(model, sources=sources).deck()
    first, *branches = ports
    links = [
        f"TL {first.tag} {first.number} {port.tag} {port.number} 50 0.0001 0 0 0 0"
        for port in branches
    ]
    return model.deck().replace("\nEX ", "\n" + "\n".join(links) + "\nEX ", 1)


def measure(root, name, model, ports, *, equal=False):
    path = root / f"{name}.nec"
    path.write_text(feed_deck(model, ports, equal=equal), encoding="ascii")
    job = run(path, job_root=root,
              expected_frequencies_mhz=[f / 1e6 for f in model.frequencies_hz()])
    rows = []
    for calculation in job.report.calculations:
        # In the equal-voltage control, sum currents from the same coupled solve.
        voltage = calculation.sources[0].voltage_v
        assert all(source.voltage_v == voltage for source in calculation.sources)
        impedance = voltage / sum(source.current_a for source in calculation.sources)
        rows.append(dict(mhz=calculation.frequency_mhz, r=impedance.real, x=impedance.imag,
                         swr_50=swr(impedance, 50)))
    return dict(engine=job.engine, version=job.version,
                z0_ohm=None if equal else 50, length_m=None if equal else .0001,
                deck=path.name, artifact=job.directory.name, rows=rows)


def score(item):
    _, result = item
    ratios = sorted((row["swr_50"] for row in result["rows"]), reverse=True)
    return tuple(round(value, 2) for value in ratios), ratios


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--resume", type=Path, help="extend a saved search with unchanged settings")
    args = parser.parse_args()
    results = EXAMPLE / "results"
    results.mkdir(exist_ok=True)
    root = args.resume.resolve() if args.resume else Path(mkdtemp(prefix="tune-80-40-20-", dir=results))
    if root.parent != results.resolve():
        parser.error("run directory must be under the example results folder")
    print(root, flush=True)
    evaluations = {}

    def solve(name, lengths, frequencies=TARGETS, pitch=inches(6), *, equal=False):
        model, ports = aligned_model(lengths, frequencies, pitch)
        return measure(root, name, model, ports, equal=equal)

    def evaluate(lengths):
        return solve("tune-" + "-".join(f"{value:g}" for value in lengths), lengths)

    def sweep(candidates):
        new = sorted(set(candidates) - evaluations.keys())
        evaluations.update(evaluate_candidates(evaluate, new, max_workers=2))
        return min(evaluations.items(), key=score)

    if args.resume:
        trace = json.loads((root / "summary.json").read_text(encoding="utf-8"))["trace"]
        for entry in trace:
            lengths = tuple(entry.pop("lengths_ft"))
            evaluations[lengths] = entry
        best = min(evaluations.items(), key=score)
    else:
        best = sweep([SEED_FT, *((*SEED_FT[:2], length) for length in range(30, 43))])
        print("20 m scan", best[0], score(best)[0], flush=True)
        for step in (1.0, .25):
            for index in range(3):
                current = best[0]
                offsets = (-3, -2, -1, 0, 1, 2, 3) if step == 1 else (-2, -1, 0, 1, 2)
                best = sweep(tuple(round(length + offset * step, 6) if i == index else length
                                   for i, length in enumerate(current)) for offset in offsets)
            print("coordinate step", step, best[0], score(best)[0], flush=True)
        for step in (.25, .125, .0625):
            around = [tuple(round(length + i * step, 6) for i in (-1, 0, 1)) for length in best[0]]
            current, _ = best
            best = sweep(product(*around))
            print("local grid", step, best[0], score(best)[0], flush=True)
            if step == .25 and best[0] != current:
                around = [tuple(round(length + i * step, 6) for i in (-1, 0, 1))
                          for length in best[0]]
                best = sweep(product(*around))
                print("recenter", step, best[0], score(best)[0], flush=True)

    # Once the upper-band lengths settle, give the 80 m wire a wider retune.
    for index, step in enumerate((.5, .125, .125)):
        current = best[0]
        best = sweep(tuple(round(length + offset * step, 6) if i == index else length
                           for i, length in enumerate(current))
                     for offset in range(-3, 4))
    around = [tuple(round(length + i * .0625, 6) for i in (-1, 0, 1)) for length in best[0]]
    best = sweep(product(*around))
    print("final retune", best[0], score(best)[0], flush=True)

    lengths, selected = best
    grid = tuple(k / 1000 for low, high in WINDOWS for k in range(low, high + 1, 5))
    label = "-".join(f"{length:g}" for length in lengths)
    final = solve(f"final-80-40-20-tl-{label}", lengths, grid)
    fine = solve(f"fine-mesh-{label}", lengths, pitch=inches(4))
    equal = solve(f"equal-voltage-{label}", lengths, equal=True)
    windows = []
    for low, high in WINDOWS:
        rows = [row for row in final["rows"] if low <= round(row["mhz"] * 1000) <= high]
        assert len(rows) == (high - low) // 5 + 1
        windows.append(dict(low_mhz=low / 1000, high_mhz=high / 1000,
                            worst=max(rows, key=lambda row: row["swr_50"]),
                            points_at_or_below_2=sum(row["swr_50"] <= 2 for row in rows),
                            points=len(rows)))
    summary = dict(lengths_ft=lengths, seed_lengths_ft=SEED_FT, seed=evaluations[SEED_FT],
                   selected=selected, final=final, fine_mesh=fine, equal_voltage=equal,
                   windows=windows, trace=[dict(lengths_ft=key, **value)
                                           for key, value in evaluations.items()])
    (root / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print("final", lengths, selected["rows"], windows, flush=True)


if __name__ == "__main__":
    main()
