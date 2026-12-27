import json
import math
import re
import subprocess
from pathlib import Path

lab = Path(__file__).resolve().parent
results = json.loads((lab / "summary.json").read_text())
for name in ("reference", "lower_height"):
    directory = lab / (name + "_average")
    directory.mkdir()
    original = (lab / name / (name + ".nec")).read_text(encoding="ascii")
    deck = original.replace("RP 0 91 360 1000 0 0 1 1", "RP 0 91 361 1002 0 0 1 1")
    (directory / "average.nec").write_text(deck, encoding="ascii")
    run = subprocess.run(
        [r"C:\4nec2\exe\nec2dxs500.exe"], cwd=directory,
        input="average.nec\naverage.out\n", text=True, capture_output=True,
        timeout=60, check=True,
    )
    (directory / "console.txt").write_text(run.stdout + run.stderr, encoding="ascii")
    report = (directory / "average.out").read_text(encoding="ascii")
    line, = (line.strip() for line in report.splitlines() if "AVERAGE POWER GAIN=" in line)
    print(name, line)
    numbers = re.findall(r"\d+\.\d+(?:E[+-]\d+)?", line)
    average = float(numbers[0])
    fraction = average / 2
    expected = results[name]["upper_space_wave_power_fraction"]
    if not math.isclose(fraction, expected, abs_tol=0.0002):
        raise ValueError(f"Built-in gain integration disagreed: {fraction} vs {expected}")
    print(f"  space-wave ratio: NEC built-in {fraction:.6f}, CSV grid {expected:.6f}")
