"""
Depth-First Search (DFS) implementation for GridBot.

Explores one direction deeply using an explicit stack before backtracking.
Maintains a visited set to guarantee termination even when aisles form loops.
"""

import time

from algorithms.common import (
    GridPos,
    SearchResult,
    format_search_result,
    get_valid_neighbors,
    is_valid_cell,
    reconstruct_path,
)
from environment.grid import WarehouseGrid


def search(grid: WarehouseGrid, start: GridPos, goal: GridPos) -> SearchResult:
    """Run Depth-First Search from start to goal on the warehouse grid."""
    start_time = time.perf_counter()
    explored_nodes: list[GridPos] = []

    if not (is_valid_cell(grid, start) and is_valid_cell(grid, goal)):
        elapsed = time.perf_counter() - start_time
        return format_search_result("DFS", False, [], explored_nodes, elapsed, grid)

    # Stack stores (node, parent) pairs so parent is recorded upon first visit
    stack: list[tuple[GridPos, GridPos | None]] = [(start, None)]
    visited: set[GridPos] = set()
    parents: dict[GridPos, GridPos | None] = {}

    while stack:
        current, parent = stack.pop()
        if current in visited:
            continue

        visited.add(current)
        parents[current] = parent
        explored_nodes.append(current)

        if current == goal:
            path = reconstruct_path(parents, start, goal)
            elapsed = time.perf_counter() - start_time
            return format_search_result("DFS", True, path, explored_nodes, elapsed, grid)

        # Reverse neighbor order so Up/Down/Left/Right priority stays intuitive when popped
        for neighbor in reversed(get_valid_neighbors(grid, current)):
            if neighbor not in visited:
                stack.append((neighbor, current))

    elapsed = time.perf_counter() - start_time
    return format_search_result("DFS", False, [], explored_nodes, elapsed, grid)
