"""
Unit tests for GridBot Phase 2 AI search algorithms and comparison analysis.

Covers all six required test scenarios:
1. Direct path with no obstacles
2. Path with several shelves (default WarehouseGrid)
3. Path requiring a longer detour
4. Path with different movement costs
5. Destination completely blocked or unreachable
6. Multiple routes with equal total cost
"""

import math
import unittest

from algorithms import (
    ALGORITHM_OPTIONS,
    run_astar,
    run_bfs,
    run_dfs,
    run_two_stage_search,
    run_ucs,
)
from environment.grid import CELL_BLOCKED, CELL_WALKABLE, WarehouseGrid
from evaluation.comparison import analyze_results, compare_all_algorithms


def make_open_grid(rows: int, cols: int) -> WarehouseGrid:
    """Create a clean, obstacle-free WarehouseGrid of custom dimensions."""
    return WarehouseGrid(rows=rows, cols=cols, use_default_layout=False)


def assert_valid_path(
    test_case: unittest.TestCase,
    grid: WarehouseGrid,
    path: list[tuple[int, int]],
    start: tuple[int, int],
    goal: tuple[int, int],
) -> None:
    """Verify path endpoints, 4-directional adjacency, and zero blocked cells."""
    test_case.assertGreaterEqual(len(path), 1)
    test_case.assertEqual(path[0], start)
    test_case.assertEqual(path[-1], goal)

    for idx, (r, c) in enumerate(path):
        test_case.assertTrue(grid.is_walkable(r, c), f"Cell {(r, c)} is not walkable.")
        if idx > 0:
            pr, pc = path[idx - 1]
            manhattan = abs(r - pr) + abs(c - pc)
            test_case.assertEqual(manhattan, 1, f"Non-adjacent step {path[idx - 1]} -> {(r, c)}")


class TestPhase2Algorithms(unittest.TestCase):
    """Test suite verifying correctness, optimality, and metrics across BFS, DFS, UCS, A*."""

    def test_case_1_direct_path_no_obstacles(self) -> None:
        """1. Direct path with no obstacles."""
        grid = make_open_grid(8, 10)
        start = (2, 1)
        goal = (2, 7)

        for name, _, fn in ALGORITHM_OPTIONS:
            res = fn(grid, start, goal)
            self.assertTrue(res.found, f"{name} should find a direct path")
            assert_valid_path(self, grid, res.path, start, goal)
            self.assertEqual(res.path_length, len(res.path) - 1)
            self.assertGreater(res.nodes_explored, 0)
            self.assertGreaterEqual(res.execution_time, 0.0)
            if name in ("BFS", "UCS", "A*"):
                self.assertEqual(res.path_length, 6)
                self.assertAlmostEqual(res.total_cost, 6.0)

    def test_case_2_default_warehouse_with_shelves(self) -> None:
        """2. Path with several shelves on the default Phase 1 WarehouseGrid."""
        grid = WarehouseGrid()
        results = []
        for name, _, fn in ALGORITHM_OPTIONS:
            res = run_two_stage_search(fn, grid)
            self.assertTrue(res.found, f"{name} failed on default warehouse")
            assert_valid_path(self, grid, res.path, grid.start_pos, grid.dispatch_pos)
            self.assertIn(grid.pickup_pos, res.path)
            self.assertEqual(res.path_length, len(res.path) - 1)
            self.assertAlmostEqual(res.total_cost, float(res.path_length))
            results.append(res)

        bfs_res, dfs_res, ucs_res, astar_res = results
        self.assertEqual(bfs_res.path_length, ucs_res.path_length)
        self.assertEqual(ucs_res.path_length, astar_res.path_length)
        self.assertGreaterEqual(dfs_res.path_length, bfs_res.path_length)
        self.assertLessEqual(astar_res.nodes_explored, ucs_res.nodes_explored)

    def test_case_3_longer_detour_around_barrier(self) -> None:
        """3. Path requiring a long detour around a U-shaped shelf wall."""
        grid = make_open_grid(9, 11)
        # Build a shelf barrier blocking direct horizontal movement
        wall_cells = [
            (2, 5), (3, 5), (4, 5), (5, 5), (6, 5),
            (2, 4), (2, 3),
            (6, 4), (6, 3),
        ]
        for r, c in wall_cells:
            grid._set_blocked(r, c, "rack")

        start = (4, 3)
        goal = (4, 7)

        results = {}
        for name, _, fn in ALGORITHM_OPTIONS:
            res = fn(grid, start, goal)
            self.assertTrue(res.found, f"{name} should find detour around barrier")
            assert_valid_path(self, grid, res.path, start, goal)
            results[name] = res

        # Shortest detour goes around x=2 -> row 1 or row 7 -> col 7 (min 12 moves)
        self.assertEqual(results["BFS"].path_length, 12)
        self.assertEqual(results["UCS"].path_length, 12)
        self.assertEqual(results["A*"].path_length, 12)

    def test_case_4_different_movement_costs(self) -> None:
        """4. Weighted grid where short-step path is expensive and detour is cheaper."""
        grid = make_open_grid(5, 7)
        start = (2, 1)
        goal = (2, 5)

        # Make the direct 4-step middle aisle very expensive (cost 10 per cell)
        for col in (2, 3, 4):
            grid.set_movement_cost(2, col, 10.0)

        # Make rows 1 and 3 blocked except row 0 detour (cost 1.0 per cell -> total cost 8)
        for col in (2, 3, 4):
            grid._set_blocked(3, col, "obstacle")
        grid._set_blocked(1, 2, "obstacle")
        grid._set_blocked(1, 3, "obstacle")
        grid._set_blocked(1, 4, "obstacle")
        # Route through row 0: (2,1)->(1,1)->(0,1)->(0,2)->(0,3)->(0,4)->(0,5)->(1,5)->(2,5) = 8 moves, cost 8.0
        # Direct route through row 2: (2,1)->(2,2)->(2,3)->(2,4)->(2,5) = 4 moves, cost 31.0

        bfs_res = run_bfs(grid, start, goal)
        dfs_res = run_dfs(grid, start, goal)
        ucs_res = run_ucs(grid, start, goal)
        astar_res = run_astar(grid, start, goal)

        self.assertTrue(bfs_res.found and dfs_res.found and ucs_res.found and astar_res.found)

        # BFS minimizes steps (4 moves) even though total cost is 31.0
        self.assertEqual(bfs_res.path_length, 4)
        self.assertAlmostEqual(bfs_res.total_cost, 31.0)

        # UCS and A* find the cheaper 8-move detour with cost 8.0
        self.assertAlmostEqual(ucs_res.total_cost, 8.0)
        self.assertAlmostEqual(astar_res.total_cost, 8.0)
        assert_valid_path(self, grid, ucs_res.path, start, goal)
        assert_valid_path(self, grid, astar_res.path, start, goal)

        analysis = analyze_results([bfs_res, dfs_res, ucs_res, astar_res])
        self.assertIn(analysis.recommended_algorithm, ("UCS", "A*"))

    def test_case_5_unreachable_destination(self) -> None:
        """5. Completely blocked / unreachable destination handled gracefully."""
        grid = make_open_grid(7, 7)
        start = (1, 1)
        goal = (5, 5)

        # Completely enclose goal with obstacles
        for r, c in [(4, 5), (5, 4), (6, 5), (5, 6)]:
            grid._set_blocked(r, c, "obstacle")

        results = []
        for name, _, fn in ALGORITHM_OPTIONS:
            res = fn(grid, start, goal)
            self.assertFalse(res.found, f"{name} must report found=False when blocked")
            self.assertEqual(res.path, [])
            self.assertEqual(res.path_length, 0)
            self.assertTrue(math.isinf(res.total_cost))
            self.assertEqual(res.status, "Unreachable")
            results.append(res)

        analysis = analyze_results(results)
        self.assertIsNone(analysis.recommended_algorithm)
        self.assertEqual(analysis.headline, "No Valid Path Found")

    def test_case_6_multiple_equal_cost_routes(self) -> None:
        """6. Multiple symmetric routes with equal total cost."""
        grid = make_open_grid(7, 7)
        # Central block creates symmetric upper and lower routes of identical cost
        for r in (2, 3, 4):
            grid._set_blocked(r, 3, "rack")

        start = (3, 1)
        goal = (3, 5)

        bfs_res = run_bfs(grid, start, goal)
        ucs_res = run_ucs(grid, start, goal)
        astar_res = run_astar(grid, start, goal)

        for res in (bfs_res, ucs_res, astar_res):
            self.assertTrue(res.found)
            assert_valid_path(self, grid, res.path, start, goal)
            self.assertEqual(res.path_length, 8)
            self.assertAlmostEqual(res.total_cost, 8.0)

        report = compare_all_algorithms(
            grid,
            start_pos=start,
            pickup_pos=None,
            dispatch_pos=goal,
            two_stage=False,
            save_charts=False,
            render_chart_surface=False,
        )
        self.assertEqual(len(report.table_rows), 4)
        self.assertIn("BFS", report.analysis.tied_on_cost)
        self.assertIn("UCS", report.analysis.tied_on_cost)
        self.assertIn("A*", report.analysis.tied_on_cost)
        self.assertIn("tied", report.analysis.explanation.lower())


if __name__ == "__main__":
    unittest.main()
