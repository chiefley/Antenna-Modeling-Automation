"""Coarse dipole sweep with an external feedline, run as a module from the repo root."""

from pathlib import Path
from tempfile import TemporaryDirectory

from src.circuits import TabulatedLine, terminal_voltage_rms
from src.nec import run
from src.nec.model import Geometry, Ground, Model, VoltageSource, feet, mhz
from src.optimization import evaluate_candidates, extremum_regions, uniform_points


FREQUENCY_MHZ = 7.05
FREQUENCY_HZ = mhz(FREQUENCY_MHZ)


def main():
    # Historical dry windowline points in dB per 100 ft, converted to dB/m.
    line = TabulatedLine(275, .88, ((mhz(6), .437 / feet(100)),
                                    (mhz(8), .459 / feet(100)))).at_frequency(FREQUENCY_HZ)

    def evaluate(length_ft):
        geometry = Geometry()
        half_span = feet(length_ft) / 2
        height = feet(75)
        wire = geometry.add_wire((0, -half_span, height), (0, half_span, height),
                                 radius_m=.001, segments=41)
        model = Model(geometry, (VoltageSource(wire.center()),), FREQUENCY_HZ,
                      ground=Ground(13, .005), description=f"{length_ft:.5f} ft dipole")
        path = model.write(root / f"dipole-{length_ft:.8f}.nec")
        job = run(path, job_root=root, expected_frequencies_mhz=(FREQUENCY_MHZ,))
        impedance = job.report.calculations[0].sources[0].impedance_ohm
        feedline = line.evaluate(impedance, feet(75))
        return {
            "engine": job.engine, "version": job.version, "antenna_ohm": impedance,
            "tuner_ohm": feedline.input_impedance_ohm,
            "voltage_v": terminal_voltage_rms(feedline.input_impedance_ohm, 100),
            "loss_db": feedline.dissipative_loss_db,
        }

    with TemporaryDirectory(prefix="nec-dipole-sweep-") as directory:
        root = Path(directory)
        coarse = evaluate_candidates(evaluate, uniform_points(64, 72, count=9), max_workers=2)
        regions = extremum_regions((length, result["voltage_v"]) for length, result in coarse)
        prior = dict(coarse)
        new_points = sorted({x for interval in regions if interval[0] < interval[1]
                             for x in uniform_points(*interval, count=9)} - prior.keys())
        refined = evaluate_candidates(evaluate, new_points, max_workers=2)
        length, result = min(coarse + refined, key=lambda item: item[1]["voltage_v"])
    print(f"{len(coarse)} coarse and {len(refined)} additional evaluations")
    print(f"Best sampled voltage: {length:.3f} ft, {result['voltage_v']:.2f} Vrms, "
          f"{result['loss_db']:.3f} dB line loss ({result['engine']} {result['version']})")


if __name__ == "__main__":
    main()
