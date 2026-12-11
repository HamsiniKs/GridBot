# GridBot – Intelligent Warehouse Robot Using Multiple AI Search Algorithms

GridBot simulates an intelligent warehouse robot that navigates through storage racks, collects packages, and delivers them to a dispatch station.

- **Phase 1**: 2D warehouse environment, navigation grid, movement-cost structure, and robot entity.
- **Phase 2**: From-scratch **BFS**, **DFS**, **Uniform Cost Search (UCS)**, and **A\* Search**, performance metrics, comparison table, and experimental best-algorithm analysis.
- **Phase 3 & Fleet Dashboard Redesign**: Smooth time-based **AGV-01** animation, two-stage package pickup and delivery, industrial fleet-management dashboard (**Top Navigation Bar**, **Left Fleet/Mission Sidebar**, **2D Main Warehouse Floor Plan** with labeled racks `R01–R08`, aisles `A1–A5`/`B1–B3`, zoom & grid toolbar, performance telemetry bar, and 4-chart Matplotlib comparison dashboard).

---

## Project Structure

```text
GridBot/
│
├── main.py                      # Main application coordinating UI, controls, and animation loop
├── requirements.txt             # Dependencies (pygame, numpy, matplotlib)
├── README.md                    # Setup, usage, and architecture documentation
├── .gitignore
│
├── environment/
│   ├── __init__.py
│   ├── fonts.py                 # Inter typography loader (Regular, Medium, SemiBold)
│   ├── grid.py                  # 2D navigation grid, cell types, movement costs, station validation
│   ├── warehouse.py             # Industrial floor plan renderer, zoom, pixel-to-grid mapping
│   └── robot.py                 # Industrial AGV-01 representation, smooth render position, cargo indicator
│
├── algorithms/
│   ├── __init__.py
│   ├── common.py                # Neighbor generation, path reconstruction, leg & journey metrics
│   ├── bfs.py                   # Breadth-First Search (FIFO queue)
│   ├── dfs.py                   # Depth-First Search (stack + visited set)
│   ├── ucs.py                   # Uniform Cost Search (priority queue)
│   └── astar.py                 # A* Search (f(n) = g(n) + h(n) with scaled Manhattan heuristic)
│
├── simulation/
│   ├── __init__.py
│   ├── movement.py              # Time-based SimulationController (Leg 1 -> Pickup -> Leg 2 -> Dispatch)
│   └── visualization.py         # Live mission status banner and delivered station badges
│
├── evaluation/
│   ├── __init__.py
│   ├── metrics.py               # Standardized metric formatting and table rows
│   └── comparison.py            # All-algorithm comparison, best-algorithm analysis, 4 Matplotlib charts
│
├── tests/
│   ├── test_algorithms.py       # Unit tests for all 6 search & optimality scenarios
│   ├── test_simulation.py       # Unit tests for animation, pickup/delivery, pause/resume, speed, reset
│   └── test_position_selection.py  # Tests for dynamic Start/Pickup/Dispatch placement & validation
│
├── assets/
│   └── fonts/                   # Bundled Inter static fonts (Regular, Medium, SemiBold)
└── results/                     # Stores generated comparison charts (comparison_charts.png)
```

---

## Installation & Execution

### 1. Activate the virtual environment (Windows PowerShell)

```powershell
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

### 4. Run the full test suite

```powershell
python -m unittest discover -s tests -v
```

---

## Simulation Workflow & Fleet Dashboard Controls

1. **Top Navigation Bar**: Displays the **GridBot** logo, **Main Warehouse**, live simulation status (**Ready**, **Running**, **Paused**, **Completed**), active robot count, completed deliveries counter, and a quick settings menu (including **Restore Default Positions**).
2. **Dynamic Warehouse Position Selection**:
   - Under **Pathfinding & Positions**, click **Set Robot Start Position**, **Set Package Pickup Position**, or **Set Dispatch Position**, then click any valid walkable aisle cell on the floor plan.
   - Blocked racks, obstacles, out-of-bounds clicks, and overlapping stations are rejected with an explanatory warning message.
   - Click **Cancel Selection** (or press `Esc`) to cancel placement without modifying positions.
   - Changing any position clears outdated routes and comparison metrics so the next run uses the updated coordinates across all four algorithms.
3. **Pathfinding Configuration (Left Sidebar)**: Choose **BFS**, **DFS**, **UCS**, or **A\*** and click **Run Selected Algorithm** to compute the two-stage mission (`Start → Pickup → Dispatch`).
3. **Mission Controls & Robot Fleet (`AGV-01`)**:
   - Click **Start Simulation** to animate `AGV-01` smoothly along the floor plan, collect the parcel at Pickup, and deliver it to Dispatch.
   - Use **Pause** / **Resume** (`Space`), **Reset** (`R`), and **Normal** / **Fast** speed settings.
4. **Main Warehouse Toolbar**: Switch between **Floor Plan** and **Comparison & Charts**, zoom in/out (`+` / `-`), toggle floor grid lines (`Grid` / `G`), and **Reset View**.
5. **Compare All Algorithms & Charts**:
   - Click **Compare All Algorithms** to evaluate BFS, DFS, UCS, and A\* under identical warehouse conditions.
   - View the comparison table (click any row to load that route onto the floor plan), **BEST ALGORITHM ANALYSIS**, and four Matplotlib comparison charts (**Path Length**, **Total Movement Cost**, **Nodes Explored**, **Execution Time**), saved to `results/comparison_charts.png`.
