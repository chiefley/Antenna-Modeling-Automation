# Tools and Dependencies

The initial toolchain is Python for orchestration, data handling, and modeling, NumPy and SciPy for complex linear algebra and optimization, Matplotlib or an equivalent for plots, and pytest for regression tests. Use standard NEC-2 input decks with resolved values. A deck intended for portable runs must avoid dependencies on 4NEC2-specific symbol extensions.

| Environment | Candidate | Evidence to establish |
| --- | --- | --- |
| Linux | NEC2C, with a candidate package for Ubuntu 24.04 | Verify installation and `nec2c -i antenna.nec -o antenna.out` on a reference deck. |
| Windows | Native NEC2D or NEC2DXS distributed with 4NEC2 | Verify the installed executables, their invocation, output, licensing, and suitability for headless execution. |
| Windows | 4NEC2 for inspection and reference runs | Evaluate the documented model-filename and `-l` invocation only if it is needed for the Windows adapter. |

Record the exact engine and version for each reference output. Keep installation paths and invocation details behind the adapter boundary. Select a reference engine and establish runtime versions and dependency management after the first reproducible runs. Decide licensing, versioning, and storage policies before committing binaries, large outputs, or other generated artifacts. Keep proprietary solver executables out of the repository unless redistribution is authorized.

Candidate references from project planning include the [Ubuntu NEC2C package](https://packages.ubuntu.com/noble/hamradio/nec2c), [NEC2C manual](https://manpages.debian.org/bookworm/nec2c/nec2c.1.en.html), [4NEC2 supplemental engines](https://qsl.net/4nec2/supfiles.htm), and [4NEC2 manual](https://hamwaves.stroobandt.com/antennas/doc/4nec2.rtf.pdf).
