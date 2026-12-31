"""Run resolved NEC decks using independent, retained job directories."""

from dataclasses import dataclass
import json
from pathlib import Path
import re
import subprocess
import tempfile
import time

from .report import FAILURE, Report, ReportError, parse_report


DEFAULT_EXECUTABLES = {
    "nec5": Path(r"C:\NEC5CL_x13\NEC5CL_x13_executable\NEC5CL_x13.exe"),
    "nec2dxs": Path(r"C:\4nec2\exe\nec2dxs500.exe"),
}


class ExecutionError(RuntimeError):
    """Solver launch, execution, or report validation failed."""

    def __init__(self, message, job_dir=None):
        self.job_dir = job_dir
        super().__init__(f"{message} (artifacts: {job_dir})" if job_dir else message)


@dataclass(frozen=True)
class Job:
    directory: Path
    engine: str
    version: str | None
    elapsed_seconds: float
    report: Report


def run(deck, *, job_root, engine="nec5", executable=None, timeout=60,
        expected_frequencies_mhz=None):
    """Execute a deck file and return its validated results and artifact location."""
    if engine not in DEFAULT_EXECUTABLES:
        raise ValueError(f"Unknown solver {engine!r}")
    program = Path(executable or DEFAULT_EXECUTABLES[engine]).resolve()
    if not program.is_file():
        raise ExecutionError(f"{engine} executable missing: {program}")
    if timeout <= 0:
        raise ValueError("Timeout must be positive")

    contents = Path(deck).read_bytes()
    root = Path(job_root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix=f"{engine}-", dir=root))
    (directory / "model.nec").write_bytes(contents)
    report_path = directory / "result.out"
    console_path = directory / "console.txt"

    arguments = [str(program)]
    # A real file preserves the two-line input protocol used by NEC2DXS.
    input_path = directory / "filenames.txt"
    input_path.write_bytes(b"model.nec\r\nresult.out\r\n" if engine == "nec2dxs" else b"")
    if engine == "nec5":
        arguments.extend(("model.nec", "result.out"))

    started = time.perf_counter()
    elapsed = None
    version = None
    exit_code = None
    error = None
    try:
        with input_path.open("rb") as stdin, console_path.open("wb") as console:
            process = subprocess.run(arguments, cwd=directory, stdin=stdin, stdout=console,
                                     stderr=subprocess.STDOUT, timeout=timeout)
        elapsed = time.perf_counter() - started
        exit_code = process.returncode
        console = console_path.read_text(encoding="ascii", errors="replace")
        if engine == "nec5" and report_path.is_file():
            with report_path.open("r", encoding="ascii", errors="replace") as stream:
                header = stream.read(512)
            banner = re.search(r"(?im)^\s*(x\d+)\s*$", header)
        else:
            banner = re.search(r"(?im)^\s*(Build\s+[\w.]+)", console)
        version = banner[1] if banner else None
        if exit_code:
            raise ExecutionError(f"{engine} exited with code {exit_code}", directory)
        diagnostic = FAILURE.search(console)
        if diagnostic:
            raise ExecutionError(f"Solver diagnostic: {diagnostic[0].strip()}", directory)
        report = parse_report(report_path, expected_frequencies_mhz=expected_frequencies_mhz)
        if report.engine != engine:
            raise ExecutionError(f"Requested {engine}, found {report.engine} report", directory)
    except ExecutionError as exc:
        error = str(exc)
        raise
    except (OSError, subprocess.TimeoutExpired, ReportError) as exc:
        error = str(exc)
        raise ExecutionError(error, directory) from exc
    finally:
        elapsed = elapsed if elapsed is not None else time.perf_counter() - started
        metadata = dict(engine=engine, version=version, executable=str(program),
                        elapsed_seconds=elapsed, exit_code=exit_code, error=error)
        (directory / "job.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    return Job(directory, engine, version, elapsed, report)
