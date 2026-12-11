"""
Common utilities and shared result structure for GridBot AI search algorithms.
"""

from dataclasses import dataclass
import time
from typing import Callable

import numpy as np

from environment.grid import CELL_BLOCKED, WarehouseGrid

GridPos = tuple[int, int]


@dataclass
class LegMetric:
    """Metrics for a single navigation leg (Leg 1 or Leg 2)."""

    label: str
    found: bool
    path_length: int
    total_cost: float
    nodes_explored: int
    execution_time: float


@dataclass
class SearchResult:
    """Consistent result container returned by every search algorithm."""

    algorithm: str
    found: bool
    path: list[GridPos]
    path_length: int
    total_cost: float
    explored_nodes: list[GridPos]
    nodes_explored: int
    execution_time: float
    stage_paths: tuple[list[GridPos], list[GridPos]] | None = None
    leg_metrics: tuple[LegMetric, LegMetric] | None = None

    @property
    def status(self) -> str:
        """Human-readable status label."""
        return "Path Found" if self.found else "Unreachable"


def is_valid_cell(grid: WarehouseGrid, pos: GridPos) -> bool:
    """Return True if pos is within grid bounds and walkable."""
    return grid.is_walkable(pos[0], pos[1])


def get_valid_neighbors(grid: WarehouseGrid, pos: GridPos) -> list[GridPos]:
    """Return valid 4-directional (Up, Down, Left, Right) walkable neighbors."""
    return grid.get_neighbors(pos[0], pos[1])


def reconstruct_path(
    parents: dict[GridPos, GridPos | None],
    start: GridPos,
    goal: GridPos,
) -> list[GridPos]:
    """Reconstruct the path from start to goal using parent pointers."""
    if goal != start and goal not in parents:
        return []

    path: list[GridPos] = []
    current: GridPos | None = goal
    while current is not None:
        path.append(current)
        if current == start:
            break
        current = parents.get(current)

    path.reverse()
    if not path or path[0] != start:
        return []
    return path


def calculate_path_cost(grid: WarehouseGrid, path: list[GridPos]) -> float:
    """Compute total movement cost for stepping along path[1:]."""
    if len(path) <= 1:
        return 0.0
    return float(sum(grid.get_movement_cost(r, c) for r, c in path[1:]))


def manhattan_distance(pos_a: GridPos, pos_b: GridPos) -> int:
    """Compute 4-directional Manhattan distance between two grid cells."""
    return abs(pos_a[0] - pos_b[0]) + abs(pos_a[1] - pos_b[1])


def get_min_step_cost(grid: WarehouseGrid) -> float:
    """Return the minimum non-negative movement cost across all walkable cells."""
    walkable_mask = grid.grid != CELL_BLOCKED
    if not np.any(walkable_mask):
        return 1.0
    min_cost = float(np.min(grid.cost_grid[walkable_mask]))
    return max(0.0, min_cost)


def format_search_result(
    algorithm: str,
    found: bool,
    path: list[GridPos],
    explored_nodes: list[GridPos],
    execution_time: float,
    grid: WarehouseGrid,
    total_cost: float | None = None,
    stage_paths: tuple[list[GridPos], list[GridPos]] | None = None,
) -> SearchResult:
    """Create a standardized SearchResult with consistent metric definitions."""
    if found and path:
        moves = max(0, len(path) - 1)
        cost = calculate_path_cost(grid, path) if total_cost is None else float(total_cost)
    else:
        path = []
        moves = 0
        cost = float("inf")

    return SearchResult(
        algorithm=algorithm,
        found=found,
        path=path,
        path_length=moves,
        total_cost=cost,
        explored_nodes=explored_nodes,
        nodes_explored=len(explored_nodes),
        execution_time=execution_time,
        stage_paths=stage_paths,
    )


def run_two_stage_search(
    algorithm_fn: Callable[[WarehouseGrid, GridPos, GridPos], SearchResult],
    grid: WarehouseGrid,
    start_pos: GridPos | None = None,
    pickup_pos: GridPos | None = None,
    dispatch_pos: GridPos | None = None,
) -> SearchResult:
    """
    Execute a search algorithm for the two-stage warehouse mission:
    Stage 1: start_pos -> pickup_pos
    Stage 2: pickup_pos -> dispatch_pos
    """
    start = grid.start_pos if start_pos is None else start_pos
    pickup = grid.pickup_pos if pickup_pos is None else pickup_pos
    dispatch = grid.dispatch_pos if dispatch_pos is None else dispatch_pos

    leg1 = algorithm_fn(grid, start, pickup)
    m1 = LegMetric(
        label="Leg 1 (Start → Pickup)",
        found=leg1.found,
        path_length=leg1.path_length,
        total_cost=leg1.total_cost,
        nodes_explored=leg1.nodes_explored,
        execution_time=leg1.execution_time,
    )
    if not leg1.found:
        m2 = LegMetric("Leg 2 (Pickup → Dispatch)", False, 0, float("inf"), 0, 0.0)
        return SearchResult(
            algorithm=leg1.algorithm,
            found=False,
            path=[],
            path_length=0,
            total_cost=float("inf"),
            explored_nodes=list(leg1.explored_nodes),
            nodes_explored=leg1.nodes_explored,
            execution_time=leg1.execution_time,
            stage_paths=None,
            leg_metrics=(m1, m2),
        )

    leg2 = algorithm_fn(grid, pickup, dispatch)
    m2 = LegMetric(
        label="Leg 2 (Pickup → Dispatch)",
        found=leg2.found,
        path_length=leg2.path_length,
        total_cost=leg2.total_cost,
        nodes_explored=leg2.nodes_explored,
        execution_time=leg2.execution_time,
    )
    combined_explored = list(leg1.explored_nodes) + list(leg2.explored_nodes)
    total_time = leg1.execution_time + leg2.execution_time

    if not leg2.found:
        return SearchResult(
            algorithm=leg1.algorithm,
            found=False,
            path=[],
            path_length=0,
            total_cost=float("inf"),
            explored_nodes=combined_explored,
            nodes_explored=len(combined_explored),
            execution_time=total_time,
            stage_paths=None,
            leg_metrics=(m1, m2),
        )

    combined_path = leg1.path + leg2.path[1:]
    return SearchResult(
        algorithm=leg1.algorithm,
        found=True,
        path=combined_path,
        path_length=leg1.path_length + leg2.path_length,
        total_cost=leg1.total_cost + leg2.total_cost,
        explored_nodes=combined_explored,
        nodes_explored=len(combined_explored),
        execution_time=total_time,
        stage_paths=(leg1.path, leg2.path),
        leg_metrics=(m1, m2),
    )


def measure_start() -> float:
    """Return high-resolution start timestamp using time.perf_counter()."""
    return time.perf_counter()
