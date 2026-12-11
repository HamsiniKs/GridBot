# GridBot – Intelligent Warehouse Robot Using Multiple AI Search Algorithms

GridBot simulates an intelligent warehouse robot that navigates through storage racks, collects packages, and delivers them to a dispatch station.

- **Phase 1** established the 2D warehouse environment, navigation grid, movement-cost structure, and robot visualization.
- **Phase 2** implements **BFS**, **DFS**, **Uniform Cost Search (UCS)**, and **A\* Search** from scratch along with single-algorithm visualization, side-by-side experimental comparison, optimal-algorithm analysis, and Matplotlib bar charts.

*(Animated robot movement and delivery playback will be added in Phase 3.)*

---

## Project Structure

```text
GridBot/
│
├── main.py                      # Pygame UI, algorithm controls, and comparison views
├── requirements.txt             # Dependencies (pygame, numpy, matplotlib)
├── README.md                    # Setup, usage, and architecture documentation
├── .gitignore
│
├── environment/
│   ├── __init__.py
│   ├── grid.py                  # 2D navigation grid, cell types, and movement costs
│   ├── warehouse.py             # Warehouse floor, racks, obstacles, explored & path overlays
│   └── robot.py                 # Robot entity representation and 2D rendering
│
├── algorithms/
│   ├── __init__.py
│   ├── common.py                # Neighbor generation, path reconstruction, SearchResult, two-stage runner
│   ├── bfs.py                   # Breadth-First Search (FIFO queue)
│   ├── dfs.py                   # Depth-First Search (stack + visited set)
│   ├── ucs.py                   # Uniform Cost Search (priority queue)
│   └── astar.py                 # A* Search (f(n) = g(n) + h(n) with scaled Manhattan heuristic)
│
├── evaluation/
│   ├── __init__.py
│   ├── metrics.py               # Standardized metric formatting and table rows
│   └── comparison.py            # All-algorithm comparison, best-algorithm analysis, Matplotlib charts
│
├── tests/
│   └── test_algorithms.py       # Unit tests covering 6 warehouse test scenarios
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

### 4. Run the Phase 2 test suite

```powershell
python -m unittest discover -s tests -v
```

---

## Using Phase 2 Features

1. **Select an Algorithm**: Under **AI ALGORITHM SELECTION** in the right panel, open the dropdown and choose:
   - `BFS – Breadth-First Search`
   - `DFS – Depth-First Search`
   - `UCS – Uniform Cost Search`
   - `A* – A-Star Search`
2. **Run Selected Algorithm**: Click **RUN SELECTED ALGORITHM** to execute the chosen algorithm on the two-stage warehouse mission (`Start (1,1) → Pickup (6,18) → Dispatch (12,2)`). The warehouse map highlights explored cells in soft amber and the two-stage route in blue/indigo, while **ALGORITHM METRICS** reports path length (moves), total cost, nodes explored, and execution time (`time.perf_counter()`).
3. **Compare All Algorithms**: Click **COMPARE ALL ALGORITHMS** to evaluate BFS, DFS, UCS, and A\* under identical grid, endpoint, and movement-cost conditions. The **Comparison & Charts** tab displays:
   - A comparison table (`Algorithm | Path Length | Total Cost | Nodes Explored | Execution Time | Status`) — click any row to inspect that algorithm's path on the warehouse map.
   - **BEST ALGORITHM ANALYSIS**, ranking valid algorithms primarily by **lowest total movement cost** and secondarily by **lowest execution time** (explicitly explaining ties and cost-vs-runtime trade-offs).
   - Three Matplotlib bar charts (**Nodes Explored**, **Execution Time**, and **Total Movement Cost**), also saved to `results/comparison_charts.png`.
4. **Reset Results**: Click **RESET RESULTS** (or press `R`) to clear overlays and metrics. Press `G` (or click **Hide/Show Grid Lines [G]**) to toggle grid lines.
