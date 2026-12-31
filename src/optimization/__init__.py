"""Independent numerical search tools for engineering investigations."""

from .scalar import SearchResult, bisect, golden_section
from .sweep import EvaluationError, evaluate_candidates, extremum_regions, root_regions, uniform_points

__all__ = [
    "EvaluationError", "SearchResult", "bisect", "evaluate_candidates", "extremum_regions",
    "golden_section", "root_regions", "uniform_points",
]
