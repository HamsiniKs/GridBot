"""
Metric formatting helpers for GridBot algorithm evaluation.
"""

import math

from algorithms.common import SearchResult


def format_cost(cost: float) -> str:
    """Format a total movement cost cleanly for display."""
    if math.isinf(cost):
        return "N/A"
    if abs(cost - round(cost)) < 1e-9:
        return str(int(round(cost)))
    return f"{cost:.2f}"


def format_execution_time(seconds: float) -> str:
    """Format execution time in milliseconds for readable comparison."""
    return f"{seconds * 1000.0:.3f} ms"


def format_path_length(result: SearchResult) -> str:
    """Format path length (number of moves) for display."""
    return str(result.path_length) if result.found else "N/A"


def result_to_table_row(result: SearchResult) -> dict[str, str]:
    """Convert a SearchResult into a comparison table row dictionary."""
    return {
        "Algorithm": result.algorithm,
        "Path Length": format_path_length(result),
        "Total Cost": format_cost(result.total_cost),
        "Nodes Explored": str(result.nodes_explored),
        "Execution Time": format_execution_time(result.execution_time),
        "Status": result.status,
    }
