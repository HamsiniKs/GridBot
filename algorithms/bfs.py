"""
Breadth-First Search (BFS) implementation for GridBot.

Explores the warehouse grid level-by-level using a FIFO queue and guarantees
a minimum-step path when all moves have equal cost.
"""

from collections import deque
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
    """Run Breadth-First Search from start to goal on the warehouse grid."""
    start_time = time.perf_counter()
    explored_nodes: list[GridPos] = []

    if not (is_valid_cell(grid, start) and is_valid_cell(grid, goal)):
        elapsed = time.perf_counter() - start_time
        return format_search_result("BFS", False, [], explored_nodes, elapsed, grid)

    queue: deque[GridPos] = deque([start])
    visited: set[GridPos] = {start}
    parents: dict[GridPos, GridPos | None] = {start: None}

    while queue:
        current = queue.popleft()
        explored_nodes.append(current)

        if current == goal:
            path = reconstruct_path(parents, start, goal)
            elapsed = time.perf_counter() - start_time
            return format_search_result("BFS", True, path, explored_nodes, elapsed, grid)

        for neighbor in get_valid_neighbors(grid, current):
            if neighbor not in visited:
                visited.add(neighbor)
                parents[neighbor] = current
                queue.append(neighbor)

    elapsed = time.perf_counter() - start_time
    return format_search_result("BFS", False, [], explored_nodes, elapsed, grid)
