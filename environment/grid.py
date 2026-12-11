"""
Navigation grid representation for GridBot.

Defines the 2D warehouse grid, cell types, coordinates, metadata,
and movement costs for future AI search algorithms (BFS, DFS, UCS, A*).
"""

import numpy as np

# Cell type constants
CELL_WALKABLE = 0
CELL_BLOCKED = 1
CELL_START = 2
CELL_PICKUP = 3
CELL_DISPATCH = 4


class WarehouseGrid:
    """Stores the 2D navigation grid, cell metadata, and movement costs."""

    def __init__(
        self,
        rows: int = 14,
        cols: int = 20,
        use_default_layout: bool = True,
    ) -> None:
        self.rows = rows
        self.cols = cols

        # Core 2D integer navigation grid
        self.grid = np.zeros((self.rows, self.cols), dtype=int)

        # Movement cost grid for future UCS and A* search (walkable = 1.0, blocked = inf)
        self.cost_grid = np.ones((self.rows, self.cols), dtype=float)

        # Metadata differentiates visual components (e.g., storage racks vs fixed obstacles)
        self.metadata = [["walkable" for _ in range(self.cols)] for _ in range(self.rows)]

        # Key warehouse coordinates (row, col)
        self.start_pos = (1, 1)
        self.pickup_pos = (6, 18)
        self.dispatch_pos = (12, 2)

        # Track rack and obstacle cell lists for rendering and statistics
        self.rack_cells: list[tuple[int, int]] = []
        self.obstacle_cells: list[tuple[int, int]] = []

        if use_default_layout:
            self.build_default_layout()

    def reset(self) -> None:
        """Reset the warehouse grid, metadata, and movement costs to initial state."""
        self.build_default_layout()

    def build_default_layout(self) -> None:
        """Populate the 2D grid with storage racks, aisles, obstacles, and key stations."""
        self.grid.fill(CELL_WALKABLE)
        self.cost_grid.fill(1.0)
        self.metadata = [["walkable" for _ in range(self.cols)] for _ in range(self.rows)]
        self.rack_cells = []
        self.obstacle_cells = []

        # Storage racks: 4 rows split into left and right bays with clear central and side aisles
        rack_rows = [2, 5, 8, 11]
        left_bay_cols = range(3, 9)    # Columns 3..8
        right_bay_cols = range(11, 17)  # Columns 11..16

        for row in rack_rows:
            for col in list(left_bay_cols) + list(right_bay_cols):
                self._set_blocked(row, col, kind="rack")

        # Fixed warehouse obstacles placed in aisles to create routing choices
        fixed_obstacles = [
            (1, 9),
            (4, 5),
            (6, 10),
            (7, 2),
            (9, 14),
            (10, 17),
        ]
        for row, col in fixed_obstacles:
            self._set_blocked(row, col, kind="obstacle")

        # Place start, pickup, and dispatch stations (all remain walkable)
        self._set_station(self.start_pos, CELL_START, "start")
        self._set_station(self.pickup_pos, CELL_PICKUP, "pickup")
        self._set_station(self.dispatch_pos, CELL_DISPATCH, "dispatch")

    def _set_blocked(self, row: int, col: int, kind: str) -> None:
        """Mark a cell as blocked (shelf or obstacle) with infinite movement cost."""
        if not self.in_bounds(row, col):
            raise ValueError(f"Blocked cell {(row, col)} is out of grid bounds.")

        self.grid[row, col] = CELL_BLOCKED
        self.cost_grid[row, col] = float(np.inf)
        self.metadata[row][col] = kind

        if kind == "rack":
            self.rack_cells.append((row, col))
        elif kind == "obstacle":
            self.obstacle_cells.append((row, col))

    def _set_station(self, pos: tuple[int, int], cell_type: int, kind: str) -> None:
        """Place a special walkable station cell on the grid."""
        row, col = pos
        if not self.in_bounds(row, col):
            raise ValueError(f"Station {kind} at {pos} is out of grid bounds.")
        if self.grid[row, col] == CELL_BLOCKED:
            raise ValueError(f"Station {kind} at {pos} cannot overlap a blocked cell.")

        self.grid[row, col] = cell_type
        self.cost_grid[row, col] = 1.0
        self.metadata[row][col] = kind

    def in_bounds(self, row: int, col: int) -> bool:
        """Return True if (row, col) is inside the grid dimensions."""
        return 0 <= row < self.rows and 0 <= col < self.cols

    def is_walkable(self, row: int, col: int) -> bool:
        """Return True if (row, col) is inside bounds and not blocked."""
        return self.in_bounds(row, col) and self.grid[row, col] != CELL_BLOCKED

    def get_cell_type(self, row: int, col: int) -> int:
        """Return the integer cell type at (row, col)."""
        return int(self.grid[row, col])

    def get_cell_metadata(self, row: int, col: int) -> str:
        """Return the descriptive metadata label at (row, col)."""
        return self.metadata[row][col]

    def get_movement_cost(self, row: int, col: int) -> float:
        """Return the movement cost for entering (row, col)."""
        return float(self.cost_grid[row, col])

    def set_movement_cost(self, row: int, col: int, cost: float) -> None:
        """Update the movement cost for a walkable cell (for future UCS/A* scenarios)."""
        if not self.is_walkable(row, col):
            raise ValueError(f"Cannot assign walkable cost to blocked cell {(row, col)}.")
        self.cost_grid[row, col] = float(cost)

    def set_station_position(
        self,
        role: str,
        new_pos: tuple[int, int],
    ) -> tuple[bool, str]:
        """
        Validate and update the Robot Start, Package Pickup, or Dispatch position.

        Returns (success, status_message). Prevents placing stations out of bounds,
        on blocked racks/obstacles, or on top of another active station.
        """
        role_config = {
            "start": ("Robot Start", CELL_START),
            "pickup": ("Package Pickup", CELL_PICKUP),
            "dispatch": ("Dispatch Station", CELL_DISPATCH),
        }
        if role not in role_config:
            return False, f"Unknown station role: {role}"

        label, cell_type = role_config[role]
        row, col = new_pos

        if not self.in_bounds(row, col):
            return False, f"Invalid location {new_pos}: outside warehouse boundaries."

        if self.grid[row, col] == CELL_BLOCKED:
            kind = self.metadata[row][col]
            blocker = "storage rack" if kind == "rack" else "fixed obstacle"
            return False, f"Invalid location {new_pos}: cannot place {label} on a {blocker}."

        other_stations = {
            "start": ("Robot Start", self.start_pos),
            "pickup": ("Package Pickup", self.pickup_pos),
            "dispatch": ("Dispatch Station", self.dispatch_pos),
        }
        for other_role, (other_label, other_pos) in other_stations.items():
            if other_role != role and new_pos == other_pos:
                return (
                    False,
                    f"Invalid location {new_pos}: cell is already occupied by {other_label}.",
                )

        old_pos = other_stations[role][1]
        if new_pos == old_pos:
            return True, f"{label} confirmed at {new_pos}."

        # Restore previous station cell to a normal walkable aisle
        old_r, old_c = old_pos
        self.grid[old_r, old_c] = CELL_WALKABLE
        self.metadata[old_r][old_c] = "walkable"

        # Assign new station cell
        self.grid[row, col] = cell_type
        self.metadata[row][col] = role
        if role == "start":
            self.start_pos = new_pos
        elif role == "pickup":
            self.pickup_pos = new_pos
        else:
            self.dispatch_pos = new_pos

        return True, f"{label} moved to {new_pos}. Run an algorithm to recalculate the route."

    def get_neighbors(self, row: int, col: int) -> list[tuple[int, int]]:
        """Return valid 4-directional walkable neighbors for (row, col)."""
        directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        neighbors = []
        for dr, dc in directions:
            nr, nc = row + dr, col + dc
            if self.is_walkable(nr, nc):
                neighbors.append((nr, nc))
        return neighbors

    def get_obstacle_count(self) -> int:
        """Return the number of fixed obstacles in the warehouse."""
        return len(self.obstacle_cells)

    def get_rack_count(self) -> int:
        """Return the number of storage rack cells in the warehouse."""
        return len(self.rack_cells)

    def get_blocked_count(self) -> int:
        """Return total blocked cells (storage racks + fixed obstacles)."""
        return int(np.sum(self.grid == CELL_BLOCKED))

    def get_walkable_count(self) -> int:
        """Return total walkable cells (aisles, start, pickup, and dispatch)."""
        return int(np.sum(self.grid != CELL_BLOCKED))
