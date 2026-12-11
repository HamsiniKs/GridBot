"""
Algorithm comparison, optimal-algorithm analysis, and Matplotlib chart generation.
"""

from dataclasses import dataclass
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
import pygame

from algorithms import ALGORITHM_OPTIONS, SearchResult, run_two_stage_search
from algorithms.common import GridPos
from environment.grid import WarehouseGrid
from evaluation.metrics import (
    format_cost,
    format_execution_time,
    result_to_table_row,
)

COST_TIE_TOLERANCE = 1e-9


@dataclass
class BestAlgorithmAnalysis:
    """Experimental recommendation derived strictly from comparison results."""

    recommended_algorithm: str | None
    tied_on_cost: list[str]
    fastest_overall: str | None
    headline: str
    explanation: str
    tradeoffs: str


@dataclass
class ComparisonReport:
    """Complete comparison output across BFS, DFS, UCS, and A*."""

    results: list[SearchResult]
    table_rows: list[dict[str, str]]
    analysis: BestAlgorithmAnalysis
    chart_surface: pygame.Surface | None
    chart_path: str | None


def analyze_results(results: list[SearchResult]) -> BestAlgorithmAnalysis:
    """
    Analyze algorithm results using actual metrics:
    1. Primary criterion: Lowest total movement cost among valid paths.
    2. Secondary criterion: Lowest execution time.
    """
    valid_results = [r for r in results if r.found]
    if not valid_results:
        return BestAlgorithmAnalysis(
            recommended_algorithm=None,
            tied_on_cost=[],
            fastest_overall=None,
            headline="No Valid Path Found",
            explanation=(
                "None of the evaluated algorithms found a valid route to the destination "
                "under the current warehouse layout."
            ),
            tradeoffs=(
                "All explored paths were blocked before reaching the target station."
            ),
        )

    min_cost = min(r.total_cost for r in valid_results)
    lowest_cost_group = [
        r for r in valid_results if abs(r.total_cost - min_cost) <= COST_TIE_TOLERANCE
    ]
    lowest_cost_group.sort(key=lambda r: (r.execution_time, r.nodes_explored))

    winner = lowest_cost_group[0]
    tied_names = [r.algorithm for r in lowest_cost_group]
    fastest_valid = min(valid_results, key=lambda r: r.execution_time)
    fewest_nodes = min(valid_results, key=lambda r: r.nodes_explored)

    if len(lowest_cost_group) > 1:
        tied_str = ", ".join(tied_names[:-1]) + f" and {tied_names[-1]}"
        headline = f"Recommended: {winner.algorithm} (Lowest Cost Tie-Break)"
        explanation = (
            f"{tied_str} tied for the lowest total movement cost ({format_cost(min_cost)}). "
            f"{winner.algorithm} is recommended because it achieved the fastest execution time "
            f"({format_execution_time(winner.execution_time)}) among the lowest-cost algorithms."
        )
    else:
        headline = f"Recommended: {winner.algorithm} (Lowest Total Cost)"
        explanation = (
            f"{winner.algorithm} achieved the uniquely lowest total movement cost "
            f"({format_cost(winner.total_cost)}) in {winner.path_length} moves, "
            f"exploring {winner.nodes_explored} nodes in "
            f"{format_execution_time(winner.execution_time)}."
        )

    # Clearly distinguish cheapest path from fastest raw runtime & node count trade-offs
    tradeoff_parts = [
        f"Optimal route length: {winner.path_length} moves | "
        f"Fewest nodes explored: {fewest_nodes.algorithm} ({fewest_nodes.nodes_explored})."
    ]
    if fastest_valid.algorithm not in tied_names:
        tradeoff_parts.append(
            f"Fastest runtime was {fastest_valid.algorithm} "
            f"({format_execution_time(fastest_valid.execution_time)}), "
            f"but its path cost was higher ({format_cost(fastest_valid.total_cost)} vs. "
            f"{format_cost(min_cost)}), so it is not optimal."
        )
    else:
        tradeoff_parts.append(
            f"Fastest valid execution: {fastest_valid.algorithm} "
            f"({format_execution_time(fastest_valid.execution_time)})."
        )

    return BestAlgorithmAnalysis(
        recommended_algorithm=winner.algorithm,
        tied_on_cost=tied_names,
        fastest_overall=fastest_valid.algorithm,
        headline=headline,
        explanation=explanation,
        tradeoffs=" ".join(tradeoff_parts),
    )


def build_comparison_charts(
    results: list[SearchResult],
    output_path: str | Path | None = "results/comparison_charts.png",
    size_px: tuple[int, int] = (814, 272),
    render_surface: bool = True,
) -> tuple[pygame.Surface | None, str | None]:
    """
    Create three side-by-side Matplotlib bar charts (Nodes Explored,
    Execution Time, and Total Movement Cost) using the light UI palette.
    """
    labels = [r.algorithm for r in results]
    nodes_vals = [r.nodes_explored for r in results]
    time_vals = [r.execution_time * 1000.0 for r in results]
    cost_vals = [0.0 if math.isinf(r.total_cost) else r.total_cost for r in results]

    bar_colors = ["#3B82F6", "#8B5CF6", "#10B981", "#F59E0B"][: len(results)]

    dpi = 100
    fig_w = max(4.0, size_px[0] / dpi)
    fig_h = max(2.0, size_px[1] / dpi)
    fig = Figure(figsize=(fig_w, fig_h), dpi=dpi, facecolor="#FFFFFF")
    axes = fig.subplots(1, 3)

    chart_specs = [
        (axes[0], "Nodes Explored", nodes_vals, "{:.0f}"),
        (axes[1], "Execution Time (ms)", time_vals, "{:.2f}"),
        (axes[2], "Total Movement Cost", cost_vals, "{:.1f}"),
    ]

    for idx, (ax, title, values, fmt) in enumerate(chart_specs):
        ax.set_facecolor("#F8FAFC")
        bars = ax.bar(labels, values, color=bar_colors, width=0.52, edgecolor="#475569", linewidth=0.6)
        ax.set_title(title, fontsize=10, fontweight="bold", color="#1F2937", pad=8)
        ax.tick_params(axis="x", labelsize=9, colors="#1F2937")
        ax.tick_params(axis="y", labelsize=8, colors="#4B5563")
        ax.grid(axis="y", linestyle="--", alpha=0.55, color="#CBD5E1")
        ax.set_axisbelow(True)

        for spine in ("top", "right"):
            ax.spines[spine].set_visible(False)
        for spine in ("left", "bottom"):
            ax.spines[spine].set_color("#CBD5E1")

        max_val = max(values) if values else 1.0
        top_limit = max_val * 1.22 if max_val > 0 else 1.0
        ax.set_ylim(0, top_limit)

        for bar_idx, bar in enumerate(bars):
            val = values[bar_idx]
            if idx == 2 and not results[bar_idx].found:
                bar.set_hatch("//")
                bar.set_alpha(0.35)
                label_text = "N/A"
            elif idx == 2 and abs(val - round(val)) < 1e-9:
                label_text = str(int(round(val)))
            else:
                label_text = fmt.format(val)

            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                bar.get_height() + top_limit * 0.03,
                label_text,
                ha="center",
                va="bottom",
                fontsize=8,
                fontweight="bold",
                color="#1F2937",
            )

    fig.tight_layout(pad=1.1, w_pad=1.4)

    saved_path: str | None = None
    if output_path is not None:
        out_file = Path(output_path)
        out_file.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(out_file, dpi=150, facecolor="#FFFFFF")
        saved_path = str(out_file)

    surface: pygame.Surface | None = None
    if render_surface:
        canvas = FigureCanvasAgg(fig)
        canvas.draw()
        raw_rgba = canvas.buffer_rgba()
        w, h = canvas.get_width_height()
        surface = pygame.image.frombuffer(raw_rgba.tobytes(), (w, h), "RGBA")

    return surface, saved_path


def compare_all_algorithms(
    grid: WarehouseGrid,
    start_pos: GridPos | None = None,
    pickup_pos: GridPos | None = None,
    dispatch_pos: GridPos | None = None,
    two_stage: bool = True,
    save_charts: bool = True,
    chart_output_path: str | Path | None = "results/comparison_charts.png",
    chart_size: tuple[int, int] = (814, 272),
    render_chart_surface: bool = True,
) -> ComparisonReport:
    """
    Run BFS, DFS, UCS, and A* under identical warehouse conditions and
    generate the comparison table, optimal-algorithm analysis, and charts.
    """
    start = grid.start_pos if start_pos is None else start_pos
    pickup = grid.pickup_pos if pickup_pos is None else pickup_pos
    dispatch = grid.dispatch_pos if dispatch_pos is None else dispatch_pos

    results: list[SearchResult] = []
    for _, _, algo_fn in ALGORITHM_OPTIONS:
        if two_stage:
            result = run_two_stage_search(
                algo_fn,
                grid,
                start_pos=start,
                pickup_pos=pickup,
                dispatch_pos=dispatch,
            )
        else:
            result = algo_fn(grid, start, dispatch)
        results.append(result)

    table_rows = [result_to_table_row(r) for r in results]
    analysis = analyze_results(results)

    chart_surface = None
    saved_path = None
    if save_charts or render_chart_surface:
        out = chart_output_path if save_charts else None
        chart_surface, saved_path = build_comparison_charts(
            results,
            output_path=out,
            size_px=chart_size,
            render_surface=render_chart_surface,
        )

    return ComparisonReport(
        results=results,
        table_rows=table_rows,
        analysis=analysis,
        chart_surface=chart_surface,
        chart_path=saved_path,
    )
