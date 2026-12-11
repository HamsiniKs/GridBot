"""
Uniform Cost Search (UCS) implementation for GridBot.

Expands the frontier node with the lowest accumulated movement cost using
a priority queue and guarantees the minimum-cost path for non-negative costs.
"""

import heapq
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
    """Run Uniform Cost Search from start to goal on the warehouse grid."""
    start_time = time.perf_counter()
    explored_nodes: list[GridPos] = []

    if not (is_valid_cell(grid, start) and is_valid_cell(grid, goal)):
        elapsed = time.perf_counter() - start_time
        return format_search_result("UCS", False, [], explored_nodes, elapsed, grid)

    counter = 0
    priority_queue: list[tuple[float, int, GridPos]] = [(0.0, counter, start)]
    best_cost: dict[GridPos, float] = {start: 0.0}
    parents: dict[GridPos, GridPos | None] = {start: None}

    while priority_queue:
        current_cost, _, current = heapq.heappop(priority_queue)

        # Skip outdated queue entries if a cheaper path was already expanded
        if current_cost > best_cost.get(current, float("inf")):
            continue

        explored_nodes.append(current)

        if current == goal:
            path = reconstruct_path(parents, start, goal)
            elapsed = time.perf_counter() - start_time
            return format_search_result(
                "UCS",
                True,
                path,
                explored_nodes,
                elapsed,
                grid,
                total_cost=current_cost,
            )

        for neighbor in get_valid_neighbors(grid, current):
            step_cost = grid.get_movement_cost(neighbor[0], neighbor[1])
            if step_cost < 0:
                raise ValueError(f"UCS requires non-negative costs; got {step_cost} at {neighbor}.")

            new_cost = current_cost + step_cost
            if new_cost < best_cost.get(neighbor, float("inf")):
                best_cost[neighbor] = new_cost
                parents[neighbor] = current
                counter += 1
                heapq.heappush(priority_queue, (new_cost, counter, neighbor))

    elapsed = time.perf_counter() - start_time
    return format_search_result("UCS", False, [], explored_nodes, elapsed, grid)
