# Numerical optimization tools

Import the toolkit from `src.optimization` with Python 3.10 or later. Candidate data and engineering objectives are defined by the investigation. The tools operate on numbers and callable functions independently of NEC.

## Sweep candidates

```python
from itertools import product
from src.optimization import evaluate_candidates, uniform_points

def evaluate(candidate):
    length, ratio = candidate
    return {"length_squared": length ** 2, "ratio": ratio}

candidates = product(uniform_points(60, 75, count=31), (1, 4))
rows = evaluate_candidates(evaluate, candidates, max_workers=4)
```

`uniform_points(lower, upper, count=...)` includes both endpoints. Supply at least two representably distinct points. Ordinary lists, generators, `range`, and `itertools.product` can supply other collections. `evaluate_candidates(function, candidates, max_workers=1)` returns a list of `(candidate, result)` pairs in input order, including repeats. Results may contain any engineering data. With two or more workers it uses a bounded thread pool, useful for independent solver processes. The candidate collection is submitted eagerly. Keep each evaluation independent and put solver timeouts and job isolation in the solver runner. Failures raise `EvaluationError` with the zero-based index, original candidate, and original exception as its cause. Already submitted work can finish before the error reaches the caller.

## Locate sampled regions and refine

Both region functions accept finite `(parameter, value)` pairs in strictly increasing parameter order. Pass a separate ordered slice for each objective or discrete configuration.

- `root_regions(samples)` returns adjacent sign-change brackets and intervals of consecutive exact zeros. A single exact zero produces a point interval. Zero samples are returned directly, so they are excluded from adjacent sign-change tests.
- `extremum_regions(samples, maximize=False, include_boundaries=True)` returns neighboring parameter values around each sampled extremum. Consecutive equal values form one plateau. A plateau must be strictly better than its adjacent values where present. Endpoints are compared with their one available neighbor. With boundaries enabled, a fully flat sweep gives one region covering the sweep. Keep distinct regions if they warrant refinement.
- When comparing final candidates, include relevant sweep points and boundaries as well as the refined samples. Neither region function establishes what happens between samples.

```python
from src.optimization import bisect, golden_section

root = bisect(lambda x: x*x - 2, 0, 2, x_tol=1e-8, max_evaluations=40)
peak = golden_section(lambda x: -(x - 0.7)**2, -1, 2, x_tol=1e-6,
                      max_evaluations=50, maximize=True)
```

Bisection assumes a continuous function with opposite endpoint signs or an exact endpoint zero. It accepts either crossing direction. The returned sample minimizes absolute residual among evaluated points. A discontinuity can also have opposite signs, so inspect the residual and physics.

Golden-section search assumes a locally unimodal objective on the selected interval. It compares the endpoints, reuses one interior point on each reduction, and takes the left reduction on ties. Flat or quantized objectives can make the refined location depend on this tie rule. If a sweep identifies multiple plausible regions, refine and compare them separately. Maximize directional gain using the desired direction's samples and function.

Both searches use finite, strictly ordered bounds, an absolute parameter tolerance `x_tol`, and an explicit `max_evaluations` of at least two. The budget includes endpoints and counts function calls, including calls that a caller may resolve from archived results. A point interval from a region function is already a candidate. `SearchResult.x` and `.value` are the best evaluated sample over the entire search, with ties resolved by first evaluation. `.interval` is the final search interval and `.history` contains all evaluated `(x, value)` pairs in call order. The best evaluated sample can lie outside the final interval. Status values are:

| Status | Meaning |
| --- | --- |
| `exact_zero` | Bisection evaluated a zero. The interval collapses to that point. |
| `tolerance` | The interval width is at most `x_tol`. |
| `evaluation_limit` | The search needed another evaluation after reaching its budget. |
| `precision_limit` | The interval cannot be reduced by the method at floating-point precision. |

Function exceptions propagate from scalar searches. Nonfinite values and invalid brackets raise `ValueError`. Verify residuals and rerun significant candidates at a suitable model resolution. A small interval gives a parameter resolution for that search and model.

## Compose an investigation

Run the [dipole and feedline example](../examples/optimization_toolkit/dipole_feedline.py) from the repository root with an installed NEC-5 solver:

```powershell
python -B -m examples.optimization_toolkit.dipole_feedline
```

It builds compact numerical NEC decks, evaluates a coarse dipole sweep with two workers, transforms each feedpoint impedance through a lossy line, and refines all sampled voltage-minimum regions while reusing the initial candidate values. It reports the best sampled tuner voltage and retains loss as a separate result. Temporary job artifacts are removed after the demonstration. The geometry, 41-segment resolution, historical soil, and fixed frequency are example assumptions.

For a multiband study, group archived antenna impedances by model identity and evaluate different feedlines and balun ratios against those same inputs. Use ordinary Python aggregation and filters. For example, compute the maximum terminal voltage, maximum loss, and minimum tuner resistance over all bands, then filter against an explicitly chosen resistance floor and loss ceiling. Compare minimum-voltage and minimum-loss candidates separately on the feasible set. Report an empty set when the stated constraints exclude all candidates. Use model identity, solver/version, segmentation, ground, excitation and frequencies in any caller-owned reuse key and label reused values separately from new solves. Keep the completed pairs and search history with those settings as provenance.

## Verification

```powershell
python -B -m unittest discover -s tests -v
```

Optimization tests run without NEC. The resonance and directional-gain tests replay exact recorded evaluations, allowing only last-bit differences in the golden-section coordinates. They use neither interpolated data nor newly generated geometries. The multiband regression transforms archived 641-segment impedances and verifies archived 1:1 and 4:1 results, feasibility, and competing objectives. To include the repository's existing live solver tests, set `$env:NEC_LIVE = "1"` before running the suite.
