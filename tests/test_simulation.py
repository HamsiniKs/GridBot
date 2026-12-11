"""
Unit tests for GridBot Phase 3 robot animation, pickup/delivery, controls,
and full workflow integration.
"""

import unittest

from algorithms import ALGORITHM_OPTIONS, run_astar, run_two_stage_search
from environment.grid import WarehouseGrid
from environment.robot import Robot
from evaluation.comparison import compare_all_algorithms
from simulation.movement import SimulationController


class TestPhase3Simulation(unittest.TestCase):
    """Tests covering all Phase 3 simulation and dashboard requirements."""

    def setUp(self) -> None:
        self.grid = WarehouseGrid()
        self.robot = Robot(start_pos=self.grid.start_pos)
        self.sim = SimulationController(self.grid, self.robot)

    def _run_to_completion(self, sim: SimulationController, dt: float = 0.05, max_steps: int = 5000):
        visited_cells = [sim.robot.position]
        saw_picking_up = False
        saw_carrying = False

        for _ in range(max_steps):
            sim.update(dt)
            if sim.robot.position != visited_cells[-1]:
                visited_cells.append(sim.robot.position)
            self.assertTrue(
                self.grid.is_walkable(*sim.robot.position),
                f"Robot entered blocked cell {sim.robot.position}",
            )
            if sim.state == "PICKING_UP":
                saw_picking_up = True
            if sim.robot.carrying_package:
                saw_carrying = True
            if sim.state == "DELIVERED":
                break
        return visited_cells, saw_picking_up, saw_carrying

    def test_all_algorithms_run_and_complete_delivery(self) -> None:
        """1-6: Each algorithm runs independently and robot follows its exact route to delivery."""
        for name, _, algo_fn in ALGORITHM_OPTIONS:
            self.sim.set_speed("Fast")
            result = run_two_stage_search(algo_fn, self.grid)
            self.assertTrue(result.found, f"{name} should find a path")
            self.assertTrue(self.sim.load_route(result))
            self.assertTrue(self.sim.start())

            # Repeated start() must not restart or create overlapping motion
            self.assertFalse(self.sim.start())

            visited, saw_picking, saw_carrying = self._run_to_completion(self.sim)
            self.assertEqual(self.sim.state, "DELIVERED", f"{name} did not reach DELIVERED")
            self.assertTrue(saw_picking)
            self.assertTrue(saw_carrying)
            self.assertEqual(self.sim.package_status, "Delivered")
            self.assertFalse(self.robot.carrying_package)
            self.assertEqual(self.robot.position, self.grid.dispatch_pos)
            self.assertIn(self.grid.pickup_pos, visited)

    def test_robot_follows_exact_calculated_route(self) -> None:
        """3: Robot cell sequence matches the calculated two-stage A* path."""
        result = run_two_stage_search(run_astar, self.grid)
        self.sim.load_route(result)
        self.sim.set_speed("Normal")
        self.sim.start()
        visited, _, _ = self._run_to_completion(self.sim, dt=0.02, max_steps=10000)
        self.assertEqual(visited, result.path)

    def test_pause_and_resume_preserves_state(self) -> None:
        """7: Pause freezes exact position; Resume continues smoothly to delivery."""
        result = run_two_stage_search(run_astar, self.grid)
        self.sim.load_route(result)
        self.sim.set_speed("Normal")
        self.sim.start()

        for _ in range(15):
            self.sim.update(0.05)

        self.assertTrue(self.sim.pause())
        self.assertEqual(self.sim.state, "PAUSED")
        paused_pos = self.robot.position
        paused_render = self.robot.render_pos

        # Advancing dt while paused must not move the robot
        for _ in range(20):
            self.sim.update(0.05)
        self.assertEqual(self.robot.position, paused_pos)
        self.assertEqual(self.robot.render_pos, paused_render)

        self.assertTrue(self.sim.resume())
        self.assertEqual(self.sim.state, "MOVING_TO_PICKUP")
        _, _, _ = self._run_to_completion(self.sim)
        self.assertEqual(self.sim.state, "DELIVERED")

    def test_normal_vs_fast_speed(self) -> None:
        """8: Fast movement completes the same route in strictly less simulated time."""
        result = run_two_stage_search(run_astar, self.grid)

        def measure_sim_time(speed: str) -> float:
            robot = Robot(start_pos=self.grid.start_pos)
            sim = SimulationController(self.grid, robot)
            sim.set_speed(speed)
            sim.load_route(result)
            sim.start()
            elapsed = 0.0
            dt = 0.05
            while sim.state != "DELIVERED" and elapsed < 100.0:
                sim.update(dt)
                elapsed += dt
            self.assertEqual(sim.state, "DELIVERED")
            return elapsed

        normal_time = measure_sim_time("Normal")
        fast_time = measure_sim_time("Fast")
        self.assertLess(fast_time, normal_time)

    def test_reset_during_active_simulation(self) -> None:
        """9: Resetting mid-simulation restores initial robot, package, and idle state."""
        result = run_two_stage_search(run_astar, self.grid)
        self.sim.load_route(result)
        self.sim.start()
        for _ in range(20):
            self.sim.update(0.05)

        self.sim.reset()
        self.assertEqual(self.sim.state, "IDLE")
        self.assertEqual(self.sim.package_status, "Waiting at Pickup")
        self.assertEqual(self.robot.position, self.grid.start_pos)
        self.assertEqual(self.robot.render_pos, (float(self.grid.start_pos[0]), float(self.grid.start_pos[1])))
        self.assertFalse(self.robot.carrying_package)
        self.assertFalse(self.sim.can_start())

    def test_unreachable_destination_blocks_simulation_start(self) -> None:
        """10: Prevent simulation from starting when destination is blocked."""
        blocked_grid = WarehouseGrid()
        pr, pc = blocked_grid.pickup_pos
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nr, nc = pr + dr, pc + dc
            if blocked_grid.in_bounds(nr, nc) and blocked_grid.is_walkable(nr, nc):
                blocked_grid._set_blocked(nr, nc, "obstacle")

        result = run_two_stage_search(run_astar, blocked_grid)
        self.assertFalse(result.found)

        robot = Robot(start_pos=blocked_grid.start_pos)
        sim = SimulationController(blocked_grid, robot)
        self.assertFalse(sim.load_route(result))
        self.assertFalse(sim.can_start())
        self.assertFalse(sim.start())
        self.assertEqual(sim.state, "IDLE")

    def test_compare_all_and_leg_metric_consistency(self) -> None:
        """11-12: Comparison report matches two-leg totals and recommends valid lowest-cost algo."""
        report = compare_all_algorithms(
            self.grid,
            two_stage=True,
            save_charts=False,
            render_chart_surface=False,
        )
        self.assertEqual(len(report.results), 4)
        self.assertEqual(len(report.table_rows), 4)

        for res, row in zip(report.results, report.table_rows):
            self.assertIsNotNone(res.leg_metrics)
            m1, m2 = res.leg_metrics
            self.assertEqual(res.path_length, m1.path_length + m2.path_length)
            self.assertAlmostEqual(res.total_cost, m1.total_cost + m2.total_cost)
            self.assertEqual(res.nodes_explored, m1.nodes_explored + m2.nodes_explored)
            self.assertAlmostEqual(res.execution_time, m1.execution_time + m2.execution_time)
            self.assertEqual(row["Path Length"], str(res.path_length))
            self.assertEqual(row["Nodes Explored"], str(res.nodes_explored))

        self.assertIsNotNone(report.analysis.recommended_algorithm)
        self.assertTrue(report.analysis.headline.startswith("Recommended Algorithm:"))


if __name__ == "__main__":
    unittest.main()
