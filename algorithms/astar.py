"""
A* Search implementation for GridBot.

Uses f(n) = g(n) + h(n) with Manhattan distance scaled by the grid's minimum
walkable step cost so the heuristic remains admissible under varied cell costs.
"""

import heapq
import time

from algorithms.common import (
    GridPos,
    SearchResult,
    format_search_result,
    get_min_step_cost,
    get_valid_neighbors,
    is_valid_cell,
    manhattan_distance,
    reconstruct_path,
)
from environment.grid import WarehouseGrid


def search(grid: WarehouseGrid, start: GridPos, goal: GridPos) -> SearchResult:
    """Run A* Search from start to goal on the warehouse grid."""
    start_time = time.perf_counter()
    explored_nodes: list[GridPos] = []

    if not (is_valid_cell(grid, start) and is_valid_cell(grid, goal)):
        elapsed = time.perf_counter() - start_time
        return format_search_result("A*", False, [], explored_nodes, elapsed, grid)

    min_step_cost = get_min_step_cost(grid)

    def heuristic(pos: GridPos) -> float:
        return manhattan_distance(pos, goal) * min_step_cost

    counter = 0
    start_f = heuristic(start)
    open_heap: list[tuple[float, float, int, GridPos]] = [(start_f, 0.0, counter, start)]
    best_g: dict[GridPos, float] = {start: 0.0}
    parents: dict[GridPos, GridPos | None] = {start: None}

    while open_heap:
        _, current_g, _, current = heapq.heappop(open_heap)

        # Skip stale entries superseded by a cheaper g-score
        if current_g > best_g.get(current, float("inf")):
            continue

        explored_nodes.append(current)

        if current == goal:
            path = reconstruct_path(parents, start, goal)
            elapsed = time.perf_counter() - start_time
            return format_search_result(
                "A*",
                True,
                path,
                explored_nodes,
                elapsed,
                grid,
                total_cost=current_g,
            )

        for neighbor in get_valid_neighbors(grid, current):
            step_cost = grid.get_movement_cost(neighbor[0], neighbor[1])
            if step_cost < 0:
                raise ValueError(f"A* requires non-negative costs; got {step_cost} at {neighbor}.")

            tentative_g = current_g + step_cost
            if tentative_g < best_g.get(neighbor, float("inf")):
                best_g[neighbor] = tentative_g
                parents[neighbor] = current
                f_score = tentative_g + heuristic(neighbor)
                counter += 1
                heapq.heappush(open_heap, (f_score, tentative_g, counter, neighbor))

    elapsed = time.perf_counter() - start_time
    return format_search_result("A*", False, [], explored_nodes, elapsed, grid)
