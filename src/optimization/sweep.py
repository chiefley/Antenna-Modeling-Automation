"""Candidate sweeps and search regions from ordered scalar samples."""

from concurrent.futures import ThreadPoolExecutor
import math


class EvaluationError(RuntimeError):
    """An evaluation failed. The original exception is available as __cause__."""

    def __init__(self, index, candidate):
        self.index = index
        self.candidate = candidate
        super().__init__(f"Evaluation {index} failed for candidate {candidate!r}")


def evaluate_candidates(function, candidates, *, max_workers=1):
    """Return ordered (candidate, result) pairs, using at most max_workers threads."""
    if type(max_workers) is not int or max_workers < 1:
        raise ValueError("max_workers must be a positive integer")

    def evaluate(item):
        index, candidate = item
        try:
            return candidate, function(candidate)
        except Exception as exc:
            raise EvaluationError(index, candidate) from exc

    indexed = enumerate(candidates)
    if max_workers == 1:
        return list(map(evaluate, indexed))
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        return list(executor.map(evaluate, indexed))


def uniform_points(lower, upper, *, count):
    """Return count equally spaced points including both bounds."""
    width = upper - lower
    if not math.isfinite(width) or width <= 0:
        raise ValueError("Bounds must be finite, ordered, and have finite width")
    if type(count) is not int or count < 2:
        raise ValueError("count must be an integer of at least two")
    points = [lower + width * (index / (count - 1)) for index in range(count - 1)]
    points.append(upper)
    if any(a >= b for a, b in zip(points, points[1:])):
        raise ValueError("Requested points are indistinguishable at floating-point precision")
    return points


def _samples(samples):
    points = tuple(samples)
    previous = -math.inf
    for x, y in points:
        if not math.isfinite(x) or not math.isfinite(y) or x <= previous:
            raise ValueError("Samples must be finite and in strictly increasing parameter order")
        previous = x
    return points


def _runs(points):
    """Yield index ranges of consecutive equal sampled values."""
    i = 0
    while i < len(points):
        j = i
        while j + 1 < len(points) and points[j + 1][1] == points[i][1]:
            j += 1
        yield i, j
        i = j + 1


def root_regions(samples):
    """Return adjacent sign-change brackets and runs of exact sampled zeros."""
    points = _samples(samples)
    regions = []
    for first, last in _runs(points):
        x, value = points[first]
        if value == 0:
            regions.append((x, points[last][0]))
        elif last + 1 < len(points):
            next_x, next_value = points[last + 1]
            if next_value != 0 and (value < 0) != (next_value < 0):
                regions.append((points[last][0], next_x))
    return regions


def extremum_regions(samples, *, maximize=False, include_boundaries=True):
    """Return brackets surrounding sampled extrema, including qualifying endpoints."""
    points = _samples(samples)
    regions = []
    better = (lambda a, b: a > b) if maximize else (lambda a, b: a < b)
    for first, last in _runs(points):
        left, right = first - 1, last + 1
        boundary = left < 0 or right == len(points)
        if boundary and not include_boundaries:
            continue
        value = points[first][1]
        if left >= 0 and not better(value, points[left][1]):
            continue
        if right < len(points) and not better(value, points[right][1]):
            continue
        regions.append((points[max(0, left)][0], points[min(len(points) - 1, right)][0]))
    return regions
