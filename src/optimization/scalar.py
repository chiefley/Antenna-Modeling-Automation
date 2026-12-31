"""Bracketed bisection and bounded golden-section search."""

from dataclasses import dataclass
import math


@dataclass(frozen=True)
class SearchResult:
    """Best evaluated pair, final interval, stop reason, and call-ordered samples."""

    x: float
    value: float
    interval: tuple[float, float]
    status: str
    history: tuple[tuple[float, float], ...]


def _validate(lower, upper, x_tol, max_evaluations):
    width = upper - lower
    if not math.isfinite(width) or width <= 0:
        raise ValueError("Bounds must be finite, ordered, and have finite width")
    if not math.isfinite(x_tol) or x_tol <= 0:
        raise ValueError("x_tol must be finite and positive")
    if type(max_evaluations) is not int or max_evaluations < 2:
        raise ValueError("max_evaluations must be an integer of at least two")


class _Trace:
    def __init__(self, function):
        self.function = function
        self.samples = {}

    def value(self, x):
        if x not in self.samples:
            value = float(self.function(x))
            if not math.isfinite(value):
                raise ValueError(f"Nonfinite function result at x={x!r}: {value!r}")
            self.samples[x] = value
        return self.samples[x]

    def result(self, lower, upper, status, score):
        history = tuple(self.samples.items())
        x, value = min(history, key=lambda pair: score(pair[1]))
        return SearchResult(x, value, (lower, upper), status, history)


def bisect(function, lower, upper, *, x_tol, max_evaluations):
    """Shrink a sign-changing bracket and return the evaluated point of least |f|."""
    _validate(lower, upper, x_tol, max_evaluations)
    trace = _Trace(function)
    left = trace.value(lower)
    if left == 0:
        return trace.result(lower, lower, "exact_zero", abs)
    right = trace.value(upper)
    if right == 0:
        return trace.result(upper, upper, "exact_zero", abs)
    negative_left = left < 0
    if negative_left == (right < 0):
        raise ValueError(f"Invalid root bracket: f({lower!r})={left!r}, f({upper!r})={right!r}")

    while upper - lower > x_tol:
        if len(trace.samples) >= max_evaluations:
            return trace.result(lower, upper, "evaluation_limit", abs)
        middle = lower + (upper - lower) / 2
        if not lower < middle < upper:
            return trace.result(lower, upper, "precision_limit", abs)
        value = trace.value(middle)
        if value == 0:
            return trace.result(middle, middle, "exact_zero", abs)
        if (value < 0) == negative_left:
            lower = middle
        else:
            upper = middle
    return trace.result(lower, upper, "tolerance", abs)


def golden_section(function, lower, upper, *, x_tol, max_evaluations, maximize=False):
    """Search a locally unimodal interval, including both endpoints as candidates."""
    _validate(lower, upper, x_tol, max_evaluations)
    trace = _Trace(function)
    trace.value(lower)
    trace.value(upper)
    score = (lambda value: -value) if maximize else (lambda value: value)
    ratio = (math.sqrt(5) - 1) / 2
    c = d = None
    while upper - lower > x_tol:
        if c is None:
            c = upper - ratio * (upper - lower)
        if d is None:
            d = lower + ratio * (upper - lower)
        if not lower < c < d < upper:
            return trace.result(lower, upper, "precision_limit", score)
        for point in (c, d):
            if point not in trace.samples and len(trace.samples) >= max_evaluations:
                return trace.result(lower, upper, "evaluation_limit", score)
            trace.value(point)
        if score(trace.value(c)) <= score(trace.value(d)):
            upper, d, c = d, c, None
        else:
            lower, c, d = c, d, None
    return trace.result(lower, upper, "tolerance", score)
