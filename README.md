# GridBot – Intelligent Warehouse Robot Using Multiple AI Search Algorithms

## Phase 1: 2D Warehouse Environment

GridBot simulates an intelligent warehouse robot that navigates through storage racks, collects packages, and delivers them to a dispatch station. **Phase 1** establishes the clean 2D warehouse graphical interface, robot entity, and internal navigation grid representation.

*(AI search algorithms—BFS, DFS, Uniform Cost Search, and A\*—will be implemented from scratch in Phase 2.)*

---

## Project Structure

```text
GridBot/
│
├── main.py                  # Launches the Pygame window, UI layout, and event loop
├── requirements.txt         # Python dependencies (pygame, numpy)
├── README.md                # Project documentation and setup guide
├── .gitignore
│
├── environment/
│   ├── __init__.py          # Package exports
│   ├── grid.py              # 2D navigation grid, cell types, coordinates, and movement costs
│   ├── warehouse.py         # Renders floor, grid lines, storage racks, obstacles, and stations
│   └── robot.py             # Stores robot state/position and draws the 2D robot icon
│
├── assets/                  # Reserved for future project assets
└── results/                 # Reserved for Phase 2 algorithm output and logs
```

---

## Installation & Execution

### 1. Activate the virtual environment (Windows PowerShell)

If you already have the local `venv` folder:

```powershell
.\venv\Scripts\Activate.ps1
```

Or create a fresh virtual environment:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```powershell
pip install -r requirements.txt
```

### 3. Run the application

```powershell
python main.py
```

### Controls

- **Close Window**: Click the window close button (`X`) to exit cleanly.
- **Toggle Grid Lines**: Press `G` or click **Hide/Show Grid Lines [G]** in the side panel.
- **Reset Environment**: Press `R` or click **Reset Environment [R]** in the side panel.

---

## How the 2D Warehouse Maps to the Navigation Grid

The warehouse floor is represented in [`environment/grid.py`](environment/grid.py) as a **14 × 20** NumPy 2D integer array (`WarehouseGrid.grid`), where each `(row, col)` entry corresponds directly to one square tile in the Pygame warehouse visualization:

| Cell Value | Constant | Visual Element | Walkable? | Default Movement Cost |
| :---: | :--- | :--- | :---: | :---: |
| `0` | `CELL_WALKABLE` | Open warehouse aisles | Yes | `1.0` |
| `1` | `CELL_BLOCKED` | Storage racks & fixed obstacles | No | `inf` |
| `2` | `CELL_START` | Robot starting pad `(1, 1)` | Yes | `1.0` |
| `3` | `CELL_PICKUP` | Green package pickup station `(6, 18)` | Yes | `1.0` |
| `4` | `CELL_DISPATCH` | Orange dispatch station `(12, 2)` | Yes | `1.0` |

### Grid & Visual Synchronization

1. **Coordinate Mapping**: `WarehouseRenderer.grid_to_rect(row, col)` maps every cell `(row, col)` to pixel rectangle `(origin_x + col * cell_size, origin_y + row * cell_size, cell_size, cell_size)`.
2. **Metadata Layer**: A parallel `metadata` 2D list distinguishes `"rack"` cells (4 rows of split storage bays across rows `2, 5, 8, 11`) from `"obstacle"` cells (6 fixed aisle obstacles) so both share cell value `1` for navigation while rendering with distinct graphics.
3. **Movement Cost Grid**: `WarehouseGrid.cost_grid` stores per-cell traversal weights (`1.0` for walkable cells and `inf` for blocked cells) to support Uniform Cost Search and A\* in Phase 2.
