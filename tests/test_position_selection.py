"""
Tests for GridBot dynamic Start, Pickup, and Dispatch position selection,
validation rules, and pathfinding/comparison recalculation.
"""

import unittest
import pygame

from environment.grid import CELL_DISPATCH, CELL_PICKUP, CELL_START, CELL_WALKABLE, WarehouseGrid
from main import GridBotApp


class TestPositionSelection(unittest.TestCase):
    """Verify interactive station placement, validation, and path recalculation."""

    def setUp(self) -> None:
        self.grid = WarehouseGrid()

    def test_valid_station_updates_and_old_cell_restored(self) -> None:
        """Moving start, pickup, and dispatch updates grid cell types and restores old cells."""
        ok1, _ = self.grid.set_station_position("start", (0, 2))
        self.assertTrue(ok1)
        self.assertEqual(self.grid.start_pos, (0, 2))
        self.assertEqual(self.grid.get_cell_type(0, 2), CELL_START)
        self.assertEqual(self.grid.get_cell_type(1, 1), CELL_WALKABLE)

        ok2, _ = self.grid.set_station_position("pickup", (4, 15))
        self.assertTrue(ok2)
        self.assertEqual(self.grid.pickup_pos, (4, 15))
        self.assertEqual(self.grid.get_cell_type(4, 15), CELL_PICKUP)
        self.assertEqual(self.grid.get_cell_type(6, 18), CELL_WALKABLE)

        ok3, _ = self.grid.set_station_position("dispatch", (13, 10))
        self.assertTrue(ok3)
        self.assertEqual(self.grid.dispatch_pos, (13, 10))
        self.assertEqual(self.grid.get_cell_type(13, 10), CELL_DISPATCH)
        self.assertEqual(self.grid.get_cell_type(12, 2), CELL_WALKABLE)

    def test_rejects_racks_obstacles_bounds_and_overlaps(self) -> None:
        """Validation blocks racks, obstacles, out-of-bounds, and duplicate station cells."""
        # Storage rack cell
        ok, msg = self.grid.set_station_position("pickup", (2, 4))
        self.assertFalse(ok)
        self.assertIn("storage rack", msg.lower())

        # Fixed obstacle cell
        ok, msg = self.grid.set_station_position("dispatch", (1, 9))
        self.assertFalse(ok)
        self.assertIn("obstacle", msg.lower())

        # Out-of-bounds cell
        ok, msg = self.grid.set_station_position("start", (-1, 0))
        self.assertFalse(ok)
        self.assertIn("outside", msg.lower())

        # Overlapping another active station
        ok, msg = self.grid.set_station_position("pickup", self.grid.start_pos)
        self.assertFalse(ok)
        self.assertIn("occupied", msg.lower())

        ok, msg = self.grid.set_station_position("dispatch", self.grid.pickup_pos)
        self.assertFalse(ok)
        self.assertIn("occupied", msg.lower())

    def test_app_selection_clears_outdated_results_and_recalculates(self) -> None:
        """Changing positions in GridBotApp clears stale results and updates paths & comparison."""
        app = GridBotApp()
        try:
            # Run initial comparison
            app.run_compare_all()
            self.assertIsNotNone(app.comparison_report)
            self.assertIsNotNone(app.current_result)

            # Activate pickup selection and cancel without changing
            app.activate_position_selection("pickup")
            self.assertEqual(app.selection_mode, "pickup")
            app.cancel_position_selection()
            self.assertIsNone(app.selection_mode)
            self.assertEqual(app.grid.pickup_pos, (6, 18))

            # Click map pixel for walkable cell (3, 15) while in pickup mode
            app.activate_position_selection("pickup")
            target_px = app.warehouse.grid_to_rect(3, 15).center
            self.assertTrue(app.handle_map_position_click(target_px))
            self.assertEqual(app.grid.pickup_pos, (3, 15))
            self.assertIsNone(app.selection_mode)
            # Outdated results cleared
            self.assertIsNone(app.current_result)
            self.assertIsNone(app.comparison_report)

            # Move start to (0, 0) and dispatch to (13, 17)
            app.activate_position_selection("start")
            self.assertTrue(app.handle_map_position_click(app.warehouse.grid_to_rect(0, 0).center))
            self.assertEqual(app.robot.position, (0, 0))

            app.activate_position_selection("dispatch")
            self.assertTrue(app.handle_map_position_click(app.warehouse.grid_to_rect(13, 17).center))

            # Re-run selected algorithm and compare all on updated positions
            app.selected_index = 3  # A*
            app.run_selected_algorithm()
            self.assertTrue(app.current_result.found)
            self.assertEqual(app.current_result.path[0], (0, 0))
            self.assertIn((3, 15), app.current_result.path)
            self.assertEqual(app.current_result.path[-1], (13, 17))

            app.run_compare_all()
            for res in app.comparison_report.results:
                self.assertTrue(res.found)
                self.assertEqual(res.path[0], (0, 0))
                self.assertEqual(res.path[-1], (13, 17))
        finally:
            pygame.quit()


if __name__ == "__main__":
    unittest.main()
