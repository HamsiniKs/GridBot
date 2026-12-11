"""
Evaluation and algorithm comparison package for GridBot Phase 2.
"""

from evaluation.comparison import (
    BestAlgorithmAnalysis,
    ComparisonReport,
    analyze_results,
    build_comparison_charts,
    compare_all_algorithms,
)
from evaluation.metrics import (
    format_cost,
    format_execution_time,
    format_path_length,
    result_to_table_row,
)

__all__ = [
    "BestAlgorithmAnalysis",
    "ComparisonReport",
    "analyze_results",
    "build_comparison_charts",
    "compare_all_algorithms",
    "format_cost",
    "format_execution_time",
    "format_path_length",
    "result_to_table_row",
]
