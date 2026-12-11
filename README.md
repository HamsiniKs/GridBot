# GridBot – Intelligent Warehouse Robot Using Multiple AI Search Algorithms

GridBot simulates an intelligent warehouse robot that navigates through storage racks, collects packages, and delivers them to a dispatch station.

- **Phase 1**: 2D warehouse environment, navigation grid, movement-cost structure, and robot entity.
- **Phase 2**: From-scratch **BFS**, **DFS**, **Uniform Cost Search (UCS)**, and **A\* Search**, performance metrics, comparison table, and experimental best-algorithm analysis.
- **Phase 3**: Smooth time-based robot animation, two-stage package pickup and delivery, interactive simulation controls (**Start**, **Pause**, **Resume**, **Reset**, **Normal / Fast** speed), and a 4-chart Matplotlib performance dashboard.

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
│   ├── grid.py                  # 2D navigation grid, cell types, and movement costs
│   ├── warehouse.py             # Warehouse floor, racks, obstacles, explored & path overlays
│   └── robot.py                 # Robot entity, smooth render position, direction, and parcel icon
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
│   └── test_simulation.py       # Unit tests for animation, pickup/delivery, pause/resume, speed, reset
│
├── assets/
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

## Simulation Workflow & Controls

1. **Algorithm Selection**: Choose **BFS**, **DFS**, **UCS**, or **A\*** from the **ALGORITHM SELECTION** dropdown.
2. **Run Selected Algorithm**: Click **Run Selected Algorithm** to compute the two-stage route:
   - **Leg 1**: Robot Start `(1, 1)` → Package Pickup `(6, 18)`
   - **Leg 2**: Package Pickup `(6, 18)` → Dispatch Station `(12, 2)`
3. **Start Simulation**: Click **Start Simulation** to watch the robot move smoothly from cell center to cell center along the calculated route, pause briefly at Pickup to collect the package (displaying the green parcel badge), and deliver it to Dispatch.
   - Simulation cannot start if no valid path exists.
   - Clicking **Start Simulation** while already moving will not spawn overlapping animations.
4. **Pause / Resume / Reset / Speed**:
   - **Pause** (or `Space`): Pauses movement while preserving exact robot position and leg state.
   - **Resume** (or `Space`): Resumes seamlessly from the paused state.
   - **Reset** (or `R`): Returns the robot to `(1, 1)`, resets package status to `Waiting at Pickup`, and clears route/comparison results.
   - **Movement Speed**: Switch between **Normal** (`4.0 cells/sec`) and **Fast** (`10.0 cells/sec`) at any time.
   - **Grid Lines**: Press `G` or click **Hide/Show Grid Lines [G]**.
5. **Compare All Algorithms & Charts**:
   - Click **Compare All Algorithms** to evaluate BFS, DFS, UCS, and A\* under identical warehouse conditions.
   - View the **Comparison Table** (click any row to load that algorithm onto the warehouse map for simulation), **BEST ALGORITHM ANALYSIS**, and four Matplotlib comparison charts (**Path Length**, **Total Movement Cost**, **Nodes Explored**, **Execution Time**), also saved to `results/comparison_charts.png`.
   - **Two-Leg Metric Aggregation**: Combined path length is `leg1.path_length + leg2.path_length`, combined cost is `leg1.total_cost + leg2.total_cost`, combined explored nodes is `leg1.nodes_explored + leg2.nodes_explored`, and combined execution time is `leg1.execution_time + leg2.execution_time` measured via `time.perf_counter()`.
