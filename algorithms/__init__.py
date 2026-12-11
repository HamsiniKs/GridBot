"""
AI search algorithms package for GridBot Phase 2.

Exports the four from-scratch search implementations and shared utilities.
"""

from algorithms.astar import search as run_astar
from algorithms.bfs import search as run_bfs
from algorithms.common import (
    SearchResult,
    calculate_path_cost,
    format_search_result,
    get_min_step_cost,
    get_valid_neighbors,
    is_valid_cell,
    manhattan_distance,
    reconstruct_path,
    run_two_stage_search,
)
from algorithms.dfs import search as run_dfs
from algorithms.ucs import search as run_ucs

ALGORITHM_OPTIONS = [
    ("BFS", "BFS – Breadth-First Search", run_bfs),
    ("DFS", "DFS – Depth-First Search", run_dfs),
    ("UCS", "UCS – Uniform Cost Search", run_ucs),
    ("A*", "A* – A-Star Search", run_astar),
]

__all__ = [
    "ALGORITHM_OPTIONS",
    "SearchResult",
    "run_bfs",
    "run_dfs",
    "run_ucs",
    "run_astar",
    "run_two_stage_search",
    "calculate_path_cost",
    "format_search_result",
    "get_min_step_cost",
    "get_valid_neighbors",
    "is_valid_cell",
    "manhattan_distance",
    "reconstruct_path",
]
