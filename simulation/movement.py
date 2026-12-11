"""
Time-based robot movement and two-stage pickup/delivery state machine.

Animates smooth cell-to-cell movement along the path calculated by the
selected AI search algorithm without blocking the Pygame event loop.
"""

from dataclasses import dataclass

from algorithms.common import GridPos, SearchResult
from environment.grid import WarehouseGrid
from environment.robot import Robot

SPEED_SETTINGS = {
    "Normal": {"cells_per_sec": 4.0, "pickup_pause_sec": 0.55},
    "Fast": {"cells_per_sec": 10.0, "pickup_pause_sec": 0.25},
}


@dataclass
class SimulationStateSnapshot:
    """Read-only view of the active simulation status for the UI."""

    state: str
    robot_status: str
    package_status: str
    current_destination: str
    delivery_message: str


class SimulationController:
    """Controls time-based robot navigation, pause/resume, speed, and pickup/delivery."""

    def __init__(self, grid: WarehouseGrid, robot: Robot) -> None:
        self.grid = grid
        self.robot = robot

        self.speed_mode: str = "Normal"
        self.state: str = "IDLE"
        self.paused_from_state: str | None = None

        self.package_status: str = "Waiting at Pickup"
        self.active_result: SearchResult | None = None

        self.leg1_path: list[GridPos] = []
        self.leg2_path: list[GridPos] = []
        self.active_path: list[GridPos] = []
        self.step_index: int = 0
        self.segment_progress: float = 0.0
        self.pickup_timer: float = 0.0

    def set_speed(self, mode: str) -> None:
        """Set movement speed to 'Normal' or 'Fast'."""
        if mode not in SPEED_SETTINGS:
            raise ValueError(f"Unsupported speed mode: {mode}")
        self.speed_mode = mode

    def reset(self) -> None:
        """Stop any active simulation and restore robot and package initial state."""
        self.state = "IDLE"
        self.paused_from_state = None
        self.package_status = "Waiting at Pickup"
        self.active_result = None
        self.leg1_path = []
        self.leg2_path = []
        self.active_path = []
        self.step_index = 0
        self.segment_progress = 0.0
        self.pickup_timer = 0.0
        self.robot.reset()

    def load_route(self, result: SearchResult) -> bool:
        """Load a computed two-stage route onto the controller without starting motion."""
        self.reset()
        self.active_result = result
        if not result.found or not result.path:
            self.robot.status = "No Valid Path"
            return False

        if result.stage_paths is not None:
            self.leg1_path, self.leg2_path = result.stage_paths
        else:
            self.leg1_path = list(result.path)
            self.leg2_path = [result.path[-1]]

        self.robot.status = f"Route Ready ({result.algorithm})"
        return True

    def can_start(self) -> bool:
        """Return True if a valid path is loaded and simulation can start or restart."""
        return (
            self.active_result is not None
            and self.active_result.found
            and len(self.leg1_path) >= 1
        )

    def start(self) -> bool:
        """Start (or restart after completion) smooth movement along the loaded route."""
        if not self.can_start():
            return False

        # Prevent overlapping starts if already moving or paused mid-route
        if self.state in ("MOVING_TO_PICKUP", "PICKING_UP", "MOVING_TO_DISPATCH", "PAUSED"):
            return False

        self.robot.reset()
        self.package_status = "Waiting at Pickup"
        self.step_index = 0
        self.segment_progress = 0.0
        self.pickup_timer = 0.0

        if len(self.leg1_path) <= 1:
            self._enter_pickup_stop()
        else:
            self.active_path = self.leg1_path
            self.state = "MOVING_TO_PICKUP"
            self.robot.status = "Moving to Pickup"
            self._update_direction(self.active_path[0], self.active_path[1])
        return True

    def pause(self) -> bool:
        """Pause active simulation without losing exact robot position."""
        if self.state in ("MOVING_TO_PICKUP", "PICKING_UP", "MOVING_TO_DISPATCH"):
            self.paused_from_state = self.state
            self.state = "PAUSED"
            self.robot.status = "Paused"
            return True
        return False

    def resume(self) -> bool:
        """Resume simulation from the paused state and position."""
        if self.state != "PAUSED" or self.paused_from_state is None:
            return False

        self.state = self.paused_from_state
        self.paused_from_state = None
        if self.state == "MOVING_TO_PICKUP":
            self.robot.status = "Moving to Pickup"
        elif self.state == "PICKING_UP":
            self.robot.status = "Collecting Package"
        elif self.state == "MOVING_TO_DISPATCH":
            self.robot.status = "Delivering Package"
        return True

    def update(self, dt: float) -> None:
        """Advance time-based animation by dt seconds."""
        if dt <= 0 or self.state in ("IDLE", "PAUSED", "DELIVERED"):
            return

        cfg = SPEED_SETTINGS[self.speed_mode]

        if self.state == "PICKING_UP":
            self.pickup_timer += dt
            if self.pickup_timer >= cfg["pickup_pause_sec"]:
                self._complete_pickup_and_start_leg2()
            return

        if self.state in ("MOVING_TO_PICKUP", "MOVING_TO_DISPATCH"):
            self._advance_along_path(dt, cfg["cells_per_sec"])

    def _advance_along_path(self, dt: float, cells_per_sec: float) -> None:
        """Interpolate smoothly from cell center to cell center along active_path."""
        if len(self.active_path) <= 1:
            self._handle_leg_finished()
            return

        self.segment_progress += dt * cells_per_sec

        while self.segment_progress >= 1.0 and self.step_index < len(self.active_path) - 1:
            self.segment_progress -= 1.0
            self.step_index += 1
            reached_cell = self.active_path[self.step_index]
            if not self.grid.is_walkable(*reached_cell):
                raise RuntimeError(f"Blocked cell encountered along path: {reached_cell}")
            self.robot.position = reached_cell

            if self.step_index == len(self.active_path) - 1:
                self.robot.render_pos = (float(reached_cell[0]), float(reached_cell[1]))
                self.segment_progress = 0.0
                self._handle_leg_finished()
                return

        if self.step_index < len(self.active_path) - 1:
            curr_r, curr_c = self.active_path[self.step_index]
            next_r, next_c = self.active_path[self.step_index + 1]
            if not self.grid.is_walkable(next_r, next_c):
                raise RuntimeError(f"Blocked next cell along path: {(next_r, next_c)}")

            self._update_direction((curr_r, curr_c), (next_r, next_c))
            t = self.segment_progress
            interp_r = curr_r + (next_r - curr_r) * t
            interp_c = curr_c + (next_c - curr_c) * t
            self.robot.render_pos = (interp_r, interp_c)
            self.robot.position = (next_r, next_c) if t >= 0.5 else (curr_r, curr_c)

    def _handle_leg_finished(self) -> None:
        """Transition when the robot arrives at the end of Leg 1 or Leg 2."""
        if self.state == "MOVING_TO_PICKUP":
            self._enter_pickup_stop()
        elif self.state == "MOVING_TO_DISPATCH":
            self._complete_delivery()

    def _enter_pickup_stop(self) -> None:
        """Pause briefly at the pickup station before collecting the package."""
        self.state = "PICKING_UP"
        self.pickup_timer = 0.0
        self.robot.position = self.grid.pickup_pos
        self.robot.render_pos = (float(self.grid.pickup_pos[0]), float(self.grid.pickup_pos[1]))
        self.robot.status = "Collecting Package"

    def _complete_pickup_and_start_leg2(self) -> None:
        """Mark package as picked up and begin navigating Leg 2 to dispatch."""
        self.package_status = "Picked Up"
        self.robot.carrying_package = True
        self.step_index = 0
        self.segment_progress = 0.0

        if len(self.leg2_path) <= 1:
            self._complete_delivery()
        else:
            self.active_path = self.leg2_path
            self.state = "MOVING_TO_DISPATCH"
            self.robot.status = "Delivering Package"
            self._update_direction(self.active_path[0], self.active_path[1])

    def _complete_delivery(self) -> None:
        """Mark delivery as completed at the dispatch station."""
        self.state = "DELIVERED"
        self.package_status = "Delivered"
        self.robot.carrying_package = False
        self.robot.position = self.grid.dispatch_pos
        self.robot.render_pos = (
            float(self.grid.dispatch_pos[0]),
            float(self.grid.dispatch_pos[1]),
        )
        self.robot.status = "Delivered"

    def _update_direction(self, current: GridPos, nxt: GridPos) -> None:
        """Orient the robot toward its current movement direction."""
        dr = nxt[0] - current[0]
        dc = nxt[1] - current[1]
        if dr < 0:
            self.robot.direction = "UP"
        elif dr > 0:
            self.robot.direction = "DOWN"
        elif dc < 0:
            self.robot.direction = "LEFT"
        elif dc > 0:
            self.robot.direction = "RIGHT"

    def get_snapshot(self) -> SimulationStateSnapshot:
        """Return formatted status labels for UI display."""
        if self.state == "IDLE":
            dest = f"Pickup {self.grid.pickup_pos}"
            msg = (
                f"Route computed via {self.active_result.algorithm}. Click Start Simulation."
                if (self.active_result and self.active_result.found)
                else (
                    "No valid path found to destination."
                    if (self.active_result and not self.active_result.found)
                    else "Select an algorithm and click Run Selected Algorithm."
                )
            )
        elif self.state == "MOVING_TO_PICKUP":
            dest = f"Pickup {self.grid.pickup_pos}"
            msg = f"Leg 1: Navigating to Pickup Station {self.grid.pickup_pos}..."
        elif self.state == "PICKING_UP":
            dest = f"Pickup {self.grid.pickup_pos}"
            msg = "Arrived at Pickup Station — collecting package..."
        elif self.state == "MOVING_TO_DISPATCH":
            dest = f"Dispatch {self.grid.dispatch_pos}"
            msg = f"Leg 2: Delivering package to Dispatch Station {self.grid.dispatch_pos}..."
        elif self.state == "PAUSED":
            dest = (
                f"Dispatch {self.grid.dispatch_pos}"
                if self.paused_from_state == "MOVING_TO_DISPATCH"
                else f"Pickup {self.grid.pickup_pos}"
            )
            msg = "Simulation paused. Click Resume to continue."
        else:  # DELIVERED
            dest = f"Dispatch {self.grid.dispatch_pos}"
            algo = self.active_result.algorithm if self.active_result else "Search"
            msg = f"Delivery Complete! Package delivered via {algo}."

        return SimulationStateSnapshot(
            state=self.state,
            robot_status=self.robot.status,
            package_status=self.package_status,
            current_destination=dest,
            delivery_message=msg,
        )
