# Development Environment

Use Git and the local working directory for development and enduring project records. VS Code is the initial editor option. Development may run on native Windows, WSL/Linux, or a cloud Linux workspace. Keep shared code and tests free of machine-specific absolute paths, shell syntax, and assumptions about installed solvers. Keep any platform-specific discovery and invocation inside the relevant solver adapter.

Use Windows and 4NEC2 to inspect geometry, visualize patterns, and obtain reference runs. Linux is an initial option for headless NEC execution. Record the platform, solver executable and version, invocation, and artifacts for each reference run. When one environment cannot run both engines, obtain versioned outputs on the other platform and use the same reference deck and comparison conventions.

The eventual portable test suite may run in GitHub Actions or another CI service. Native Windows and WSL are both options for local agent work. A local LLM on an RTX 3090 with 24 GB VRAM is a possible future development tool. The numerical program, validated models, and engineering records must remain usable independently of an LLM or hosting service.

Record verified installation, setup, and run commands as the reference execution story establishes them. See [Tools and Dependencies](Tools-and-Dependencies.md) for the proposed toolchain.
