"""
GridBot – Phase 2: AI Search Algorithms and Algorithm Comparison.

Extends the Phase 1 Pygame interface with interactive search algorithm
selection, path & explored-cell visualization, multi-algorithm comparison
table, experimental best-algorithm analysis, and Matplotlib bar charts.
"""

import sys
import pygame

from algorithms import ALGORITHM_OPTIONS, SearchResult, run_two_stage_search
from environment.grid import WarehouseGrid
from environment.robot import Robot
from environment.warehouse import WarehouseRenderer
from evaluation import ComparisonReport, compare_all_algorithms
from evaluation.metrics import format_cost, format_execution_time

# Window configuration
WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 750
FPS = 60

# Clean light UI color palette (matching Phase 1)
BG_COLOR = (244, 246, 249)          # Light grey background (#F4F6F9)
PANEL_BG = (255, 255, 255)          # White card/panel surface (#FFFFFF)
BORDER_COLOR = (220, 225, 232)      # Subtle panel border (#DCE1E8)
DIVIDER_COLOR = (238, 242, 246)     # Subtle row divider (#EEF2F6)
TEXT_PRIMARY = (31, 41, 55)         # Dark grey main text (#1F2937)
TEXT_SECONDARY = (107, 114, 128)    # Muted grey subtitle/labels (#6B7280)
ACCENT_BLUE = (37, 99, 235)         # Primary accent blue (#2563EB)
ACCENT_BLUE_DARK = (29, 78, 216)
ACCENT_BLUE_LIGHT = (239, 246, 255) # Soft blue fill (#EFF6FF)
ACCENT_BLUE_BORDER = (191, 219, 254)
ACCENT_GREEN = (22, 163, 74)        # Pickup / optimal green (#16A34A)
ACCENT_GREEN_LIGHT = (240, 253, 244)
ACCENT_GREEN_BORDER = (187, 247, 208)
ACCENT_ORANGE = (234, 88, 12)       # Dispatch orange (#EA580C)
ACCENT_RED = (220, 38, 38)          # Unreachable / error red (#DC2626)
BUTTON_BG = (248, 250, 252)
BUTTON_HOVER = (239, 246, 255)
TABLE_HEADER_BG = (248, 250, 252)


class GridBotApp:
    """Manages the Pygame window, layout, algorithm execution, and rendering loop."""

    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption("GridBot – Phase 2: AI Search & Comparison")

        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        self.clock = pygame.time.Clock()
        self.running = True

        # Initialize fonts
        self.font_title = pygame.font.SysFont("segoeui", 23, bold=True)
        self.font_subtitle = pygame.font.SysFont("segoeui", 13)
        self.font_badge = pygame.font.SysFont("segoeui", 12, bold=True)
        self.font_section = pygame.font.SysFont("segoeui", 13, bold=True)
        self.font_panel_title = pygame.font.SysFont("segoeui", 16, bold=True)
        self.font_label = pygame.font.SysFont("segoeui", 12)
        self.font_value = pygame.font.SysFont("segoeui", 12, bold=True)
        self.font_small = pygame.font.SysFont("segoeui", 11)
        self.font_button = pygame.font.SysFont("segoeui", 12, bold=True)

        # Layout rectangles
        self.header_rect = pygame.Rect(0, 0, WINDOW_WIDTH, 70)
        self.main_panel_rect = pygame.Rect(16, 84, 834, 650)
        self.info_panel_rect = pygame.Rect(866, 84, 318, 650)

        # Warehouse canvas sits inside main_panel_rect with room for top bar & bottom legend
        canvas_rect = pygame.Rect(
            self.main_panel_rect.x + 12,
            self.main_panel_rect.y + 48,
            self.main_panel_rect.width - 24,
            self.main_panel_rect.height - 96,
        )

        # Environment state (reuses Phase 1 grid, renderer, and robot)
        self.grid = WarehouseGrid(rows=14, cols=20)
        self.warehouse = WarehouseRenderer(self.grid, canvas_rect)
        self.robot = Robot(start_pos=self.grid.start_pos, direction="RIGHT")

        # Algorithm selection & search results state
        self.selected_index = 0
        self.dropdown_open = False
        self.active_view = "warehouse"  # "warehouse" or "comparison"
        self.current_result: SearchResult | None = None
        self.comparison_report: ComparisonReport | None = None
        self.comparison_row_rects: list[tuple[pygame.Rect, int]] = []

        # View switcher buttons inside main_panel_rect header
        self.warehouse_tab_btn = pygame.Rect(self.main_panel_rect.right - 318, 93, 140, 28)
        self.comparison_tab_btn = pygame.Rect(self.main_panel_rect.right - 170, 93, 154, 28)

        # Right-panel controls
        ctrl_x = self.info_panel_rect.x + 18
        ctrl_w = self.info_panel_rect.width - 36
        self.dropdown_rect = pygame.Rect(ctrl_x, 124, ctrl_w, 34)
        self.run_btn = pygame.Rect(ctrl_x, 168, ctrl_w, 36)
        self.compare_btn = pygame.Rect(ctrl_x, 212, ctrl_w, 36)
        self.reset_results_btn = pygame.Rect(ctrl_x, 256, ctrl_w, 36)
        self.toggle_grid_btn = pygame.Rect(ctrl_x, 682, ctrl_w, 36)

    def handle_events(self) -> None:
        """Process window close, keyboard shortcuts, dropdowns, and buttons."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_g:
                    self.warehouse.toggle_grid_lines()
                elif event.key == pygame.K_r:
                    self.reset_results()
                elif event.key == pygame.K_ESCAPE:
                    self.dropdown_open = False

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self._handle_left_click(event.pos)

    def _handle_left_click(self, pos: tuple[int, int]) -> None:
        """Handle mouse clicks with proper dropdown layering priority."""
        if self.dropdown_open:
            for idx, option_rect in enumerate(self._get_dropdown_option_rects()):
                if option_rect.collidepoint(pos):
                    self.selected_index = idx
                    self.dropdown_open = False
                    if self.comparison_report is not None:
                        self.current_result = self.comparison_report.results[idx]
                    return
            self.dropdown_open = False
            if self.dropdown_rect.collidepoint(pos):
                return

        if self.dropdown_rect.collidepoint(pos):
            self.dropdown_open = True
            return

        if self.warehouse_tab_btn.collidepoint(pos):
            self.active_view = "warehouse"
        elif self.comparison_tab_btn.collidepoint(pos):
            self.active_view = "comparison"
        elif self.run_btn.collidepoint(pos):
            self.run_selected_algorithm()
        elif self.compare_btn.collidepoint(pos):
            self.run_compare_all()
        elif self.reset_results_btn.collidepoint(pos):
            self.reset_results()
        elif self.toggle_grid_btn.collidepoint(pos):
            self.warehouse.toggle_grid_lines()
        elif self.active_view == "comparison" and self.comparison_report is not None:
            for row_rect, idx in self.comparison_row_rects:
                if row_rect.collidepoint(pos):
                    self.selected_index = idx
                    self.current_result = self.comparison_report.results[idx]
                    self.active_view = "warehouse"
                    break

    def _get_dropdown_option_rects(self) -> list[pygame.Rect]:
        """Return pixel rectangles for each expanded dropdown item."""
        rects = []
        for idx in range(len(ALGORITHM_OPTIONS)):
            rects.append(
                pygame.Rect(
                    self.dropdown_rect.x,
                    self.dropdown_rect.bottom + 2 + idx * 32,
                    self.dropdown_rect.width,
                    32,
                )
            )
        return rects

    def run_selected_algorithm(self) -> None:
        """Execute only the currently selected search algorithm and visualize its path."""
        _, _, algo_fn = ALGORITHM_OPTIONS[self.selected_index]
        self.current_result = run_two_stage_search(algo_fn, self.grid)
        self.robot.status = (
            f"Path Ready ({self.current_result.algorithm})"
            if self.current_result.found
            else "Destination Unreachable"
        )
        self.active_view = "warehouse"

    def run_compare_all(self) -> None:
        """Run all four algorithms under identical conditions and open comparison view."""
        chart_area_w = self.main_panel_rect.width - 36
        chart_area_h = 268
        self.comparison_report = compare_all_algorithms(
            self.grid,
            two_stage=True,
            save_charts=True,
            chart_output_path="results/comparison_charts.png",
            chart_size=(chart_area_w, chart_area_h),
            render_chart_surface=True,
        )
        self.current_result = self.comparison_report.results[self.selected_index]
        winner = self.comparison_report.analysis.recommended_algorithm
        self.robot.status = f"Compared (Best: {winner})" if winner else "No Valid Route"
        self.active_view = "comparison"

    def reset_results(self) -> None:
        """Clear algorithm outputs and restore the clean initial environment."""
        self.grid.reset()
        self.robot.reset()
        self.current_result = None
        self.comparison_report = None
        self.dropdown_open = False
        self.active_view = "warehouse"

    def draw(self) -> None:
        """Render the complete application window."""
        self.screen.fill(BG_COLOR)
        self._draw_header()
        self._draw_main_panel()
        self._draw_info_panel()
        pygame.display.flip()

    def _draw_header(self) -> None:
        """Draw the clean top header with project title and current phase badge."""
        pygame.draw.rect(self.screen, PANEL_BG, self.header_rect)
        pygame.draw.line(
            self.screen,
            BORDER_COLOR,
            (0, self.header_rect.bottom - 1),
            (WINDOW_WIDTH, self.header_rect.bottom - 1),
            1,
        )

        # Small blue icon emblem beside title
        icon_rect = pygame.Rect(20, 15, 40, 40)
        pygame.draw.rect(self.screen, ACCENT_BLUE, icon_rect, border_radius=8)
        visor = pygame.Rect(27, 24, 26, 12)
        pygame.draw.rect(self.screen, PANEL_BG, visor, border_radius=4)
        pygame.draw.circle(self.screen, TEXT_PRIMARY, (34, 30), 2)
        pygame.draw.circle(self.screen, TEXT_PRIMARY, (46, 30), 2)

        # Project title and subtitle
        title_surf = self.font_title.render("GridBot", True, TEXT_PRIMARY)
        subtitle_surf = self.font_subtitle.render(
            "Intelligent Warehouse Robot Simulation", True, TEXT_SECONDARY
        )
        self.screen.blit(title_surf, (74, 12))
        self.screen.blit(subtitle_surf, (74, 42))

        # Phase badge on the right
        badge_text = "Phase 2 – AI Search & Comparison"
        badge_surf = self.font_badge.render(badge_text, True, ACCENT_BLUE)
        badge_w = badge_surf.get_width() + 26
        badge_rect = pygame.Rect(WINDOW_WIDTH - badge_w - 20, 19, badge_w, 32)
        pygame.draw.rect(self.screen, ACCENT_BLUE_LIGHT, badge_rect, border_radius=16)
        pygame.draw.rect(self.screen, ACCENT_BLUE_BORDER, badge_rect, width=1, border_radius=16)
        self.screen.blit(badge_surf, badge_surf.get_rect(center=badge_rect.center))

    def _draw_main_panel(self) -> None:
        """Draw the left workspace card (Warehouse View or Comparison View)."""
        pygame.draw.rect(self.screen, PANEL_BG, self.main_panel_rect, border_radius=10)
        pygame.draw.rect(
            self.screen, BORDER_COLOR, self.main_panel_rect, width=1, border_radius=10
        )

        header_x = self.main_panel_rect.x + 20
        header_y = self.main_panel_rect.y + 13
        panel_title = (
            "2D Warehouse Layout"
            if self.active_view == "warehouse"
            else "Algorithm Comparison & Analysis"
        )
        title_surf = self.font_panel_title.render(panel_title, True, TEXT_PRIMARY)
        self.screen.blit(title_surf, (header_x, header_y))

        # View switcher tabs
        self._draw_tab_button(
            self.warehouse_tab_btn,
            "Warehouse View",
            active=(self.active_view == "warehouse"),
        )
        self._draw_tab_button(
            self.comparison_tab_btn,
            "Comparison & Charts",
            active=(self.active_view == "comparison"),
        )

        pygame.draw.line(
            self.screen,
            DIVIDER_COLOR,
            (self.main_panel_rect.x + 16, self.main_panel_rect.y + 44),
            (self.main_panel_rect.right - 16, self.main_panel_rect.y + 44),
            1,
        )

        if self.active_view == "warehouse":
            self._draw_warehouse_content()
        else:
            self._draw_comparison_content()

    def _draw_tab_button(self, rect: pygame.Rect, label: str, active: bool) -> None:
        """Draw a segmented view tab button."""
        bg = ACCENT_BLUE_LIGHT if active else BUTTON_BG
        border = ACCENT_BLUE if active else BORDER_COLOR
        fg = ACCENT_BLUE if active else TEXT_SECONDARY
        pygame.draw.rect(self.screen, bg, rect, border_radius=6)
        pygame.draw.rect(self.screen, border, rect, width=1, border_radius=6)
        text_surf = self.font_small.render(label, True, fg)
        self.screen.blit(text_surf, text_surf.get_rect(center=rect.center))

    def _draw_warehouse_content(self) -> None:
        """Draw the 2D warehouse grid, active search path overlays, robot, and legend strip."""
        explored = self.current_result.explored_nodes if self.current_result else None
        path = self.current_result.path if self.current_result else None
        stage_paths = self.current_result.stage_paths if self.current_result else None

        self.warehouse.draw(
            self.screen,
            explored_cells=explored,
            path=path,
            stage_paths=stage_paths,
        )
        self.robot.draw(
            self.screen,
            self.warehouse.origin_x,
            self.warehouse.origin_y,
            self.warehouse.cell_size,
        )

        # Compact bottom legend strip inside main panel
        legend_y = self.main_panel_rect.bottom - 30
        pygame.draw.line(
            self.screen,
            DIVIDER_COLOR,
            (self.main_panel_rect.x + 16, legend_y - 10),
            (self.main_panel_rect.right - 16, legend_y - 10),
            1,
        )

        legend_items = [
            ("Rack", (100, 116, 139), (71, 85, 105)),
            ("Obstacle", (250, 204, 21), (71, 85, 105)),
            ("Start", (37, 99, 235), (29, 78, 216)),
            ("Pickup", (220, 252, 231), (22, 163, 74)),
            ("Dispatch", (255, 237, 213), (234, 88, 12)),
            ("Explored", (254, 243, 199), (252, 211, 77)),
            ("Path (Start→Pick)", (37, 99, 235), (37, 99, 235)),
            ("Path (Pick→Disp)", (79, 70, 229), (79, 70, 229)),
        ]

        lx = self.main_panel_rect.x + 20
        for name, fill, border in legend_items:
            swatch = pygame.Rect(lx, legend_y, 13, 13)
            pygame.draw.rect(self.screen, fill, swatch, border_radius=3)
            pygame.draw.rect(self.screen, border, swatch, width=1, border_radius=3)
            txt = self.font_small.render(name, True, TEXT_PRIMARY)
            self.screen.blit(txt, (lx + 17, legend_y - 1))
            lx += 17 + txt.get_width() + 14

    def _draw_comparison_content(self) -> None:
        """Draw the comparison table, BEST ALGORITHM ANALYSIS, and Matplotlib charts."""
        self.comparison_row_rects = []
        x = self.main_panel_rect.x + 18
        w = self.main_panel_rect.width - 36

        if self.comparison_report is None:
            empty_box = pygame.Rect(x, self.main_panel_rect.y + 80, w, 160)
            pygame.draw.rect(self.screen, BUTTON_BG, empty_box, border_radius=8)
            pygame.draw.rect(self.screen, BORDER_COLOR, empty_box, width=1, border_radius=8)
            msg1 = self.font_panel_title.render(
                "No Comparison Results Yet", True, TEXT_PRIMARY
            )
            msg2 = self.font_label.render(
                "Click COMPARE ALL ALGORITHMS in the right panel to evaluate BFS, DFS, UCS, and A*.",
                True,
                TEXT_SECONDARY,
            )
            self.screen.blit(msg1, msg1.get_rect(center=(empty_box.centerx, empty_box.centery - 14)))
            self.screen.blit(msg2, msg2.get_rect(center=(empty_box.centerx, empty_box.centery + 14)))
            return

        # 1. Comparison Table
        y = self.main_panel_rect.y + 54
        table_header = self.font_section.render(
            "COMPARISON TABLE  (Click a row to view its path on the warehouse map)",
            True,
            TEXT_PRIMARY,
        )
        self.screen.blit(table_header, (x, y))
        y += 22

        col_specs = [
            ("Algorithm", 110),
            ("Path Length", 115),
            ("Total Cost", 115),
            ("Nodes Explored", 135),
            ("Execution Time", 145),
            ("Status", w - 620),
        ]

        header_rect = pygame.Rect(x, y, w, 28)
        pygame.draw.rect(self.screen, TABLE_HEADER_BG, header_rect, border_radius=4)
        pygame.draw.rect(self.screen, BORDER_COLOR, header_rect, width=1, border_radius=4)

        cx = x + 12
        for col_name, col_w in col_specs:
            lbl = self.font_value.render(col_name, True, TEXT_SECONDARY)
            self.screen.blit(lbl, (cx, y + 6))
            cx += col_w
        y += 30

        winner_name = self.comparison_report.analysis.recommended_algorithm
        mouse_pos = pygame.mouse.get_pos()

        for idx, row_data in enumerate(self.comparison_report.table_rows):
            row_rect = pygame.Rect(x, y, w, 28)
            self.comparison_row_rects.append((row_rect, idx))

            is_winner = row_data["Algorithm"] == winner_name
            hovered = row_rect.collidepoint(mouse_pos)
            row_bg = (
                ACCENT_GREEN_LIGHT
                if is_winner
                else (BUTTON_HOVER if hovered else PANEL_BG)
            )
            pygame.draw.rect(self.screen, row_bg, row_rect)
            pygame.draw.line(self.screen, DIVIDER_COLOR, (x, row_rect.bottom), (x + w, row_rect.bottom), 1)

            cx = x + 12
            for col_name, col_w in col_specs:
                val = row_data[col_name]
                color = TEXT_PRIMARY
                if col_name == "Status":
                    color = ACCENT_GREEN if val == "Path Found" else ACCENT_RED
                elif col_name == "Algorithm" and is_winner:
                    color = ACCENT_GREEN
                font = self.font_value if col_name in ("Algorithm", "Status") else self.font_label
                cell_surf = font.render(val, True, color)
                self.screen.blit(cell_surf, (cx, y + 6))
                cx += col_w
            y += 28

        # 2. BEST ALGORITHM ANALYSIS Section
        y += 12
        analysis_title = self.font_section.render("BEST ALGORITHM ANALYSIS", True, TEXT_PRIMARY)
        self.screen.blit(analysis_title, (x, y))
        y += 22

        analysis = self.comparison_report.analysis
        analysis_box = pygame.Rect(x, y, w, 108)
        box_bg = ACCENT_GREEN_LIGHT if analysis.recommended_algorithm else (254, 242, 242)
        box_border = ACCENT_GREEN_BORDER if analysis.recommended_algorithm else (254, 202, 202)
        headline_color = ACCENT_GREEN if analysis.recommended_algorithm else ACCENT_RED

        pygame.draw.rect(self.screen, box_bg, analysis_box, border_radius=8)
        pygame.draw.rect(self.screen, box_border, analysis_box, width=1, border_radius=8)

        ay = analysis_box.y + 10
        head_surf = self.font_panel_title.render(analysis.headline, True, headline_color)
        self.screen.blit(head_surf, (x + 14, ay))
        ay += 24

        for line in self._wrap_text(self.font_label, analysis.explanation, w - 28):
            self.screen.blit(self.font_label.render(line, True, TEXT_PRIMARY), (x + 14, ay))
            ay += 17

        ay += 2
        for line in self._wrap_text(self.font_small, analysis.tradeoffs, w - 28):
            self.screen.blit(self.font_small.render(line, True, TEXT_SECONDARY), (x + 14, ay))
            ay += 15

        # 3. Matplotlib Bar Charts
        chart_y = analysis_box.bottom + 10
        if self.comparison_report.chart_surface is not None:
            chart_frame = pygame.Rect(x, chart_y, w, 270)
            pygame.draw.rect(self.screen, PANEL_BG, chart_frame, border_radius=6)
            pygame.draw.rect(self.screen, BORDER_COLOR, chart_frame, width=1, border_radius=6)
            self.screen.blit(self.comparison_report.chart_surface, (x + 1, chart_y + 1))

    def _draw_info_panel(self) -> None:
        """Draw the right-hand algorithm selection, metrics, and environment panel."""
        pygame.draw.rect(self.screen, PANEL_BG, self.info_panel_rect, border_radius=10)
        pygame.draw.rect(self.screen, BORDER_COLOR, self.info_panel_rect, width=1, border_radius=10)

        x = self.info_panel_rect.x + 18
        right_x = self.info_panel_rect.right - 18
        mouse_pos = pygame.mouse.get_pos()

        # Section 1: AI ALGORITHM SELECTION
        self.screen.blit(
            self.font_section.render("AI ALGORITHM SELECTION", True, TEXT_PRIMARY),
            (x, self.info_panel_rect.y + 14),
        )

        # Dropdown button
        dd_hovered = self.dropdown_rect.collidepoint(mouse_pos)
        dd_border = ACCENT_BLUE if (self.dropdown_open or dd_hovered) else BORDER_COLOR
        pygame.draw.rect(self.screen, PANEL_BG, self.dropdown_rect, border_radius=6)
        pygame.draw.rect(self.screen, dd_border, self.dropdown_rect, width=1, border_radius=6)

        _, selected_label, _ = ALGORITHM_OPTIONS[self.selected_index]
        dd_text = self.font_value.render(selected_label, True, TEXT_PRIMARY)
        self.screen.blit(dd_text, (self.dropdown_rect.x + 10, self.dropdown_rect.y + 9))

        # Chevron arrow
        cx = self.dropdown_rect.right - 16
        cy = self.dropdown_rect.centery
        chevron = (
            [(cx - 4, cy + 2), (cx + 4, cy + 2), (cx, cy - 3)]
            if self.dropdown_open
            else [(cx - 4, cy - 2), (cx + 4, cy - 2), (cx, cy + 3)]
        )
        pygame.draw.polygon(self.screen, TEXT_SECONDARY, chevron)

        # Action buttons
        self._draw_button(self.run_btn, "RUN SELECTED ALGORITHM", mouse_pos, primary=True)
        self._draw_button(self.compare_btn, "COMPARE ALL ALGORITHMS", mouse_pos)
        self._draw_button(self.reset_results_btn, "RESET RESULTS", mouse_pos)

        # Section 2: Selected Algorithm Metrics
        y = 308
        pygame.draw.line(self.screen, DIVIDER_COLOR, (x, y), (right_x, y), 1)
        y += 12
        self.screen.blit(
            self.font_section.render("ALGORITHM METRICS", True, TEXT_PRIMARY),
            (x, y),
        )
        y += 26

        if self.current_result is not None:
            res = self.current_result
            status_color = ACCENT_GREEN if res.found else ACCENT_RED
            metric_rows = [
                ("Algorithm", res.algorithm, ACCENT_BLUE),
                ("Status", res.status, status_color),
                ("Path Length", f"{res.path_length} moves" if res.found else "N/A", TEXT_PRIMARY),
                ("Total Cost", format_cost(res.total_cost), TEXT_PRIMARY),
                ("Nodes Explored", str(res.nodes_explored), TEXT_PRIMARY),
                ("Execution Time", format_execution_time(res.execution_time), TEXT_PRIMARY),
            ]
        else:
            short_name = ALGORITHM_OPTIONS[self.selected_index][0]
            metric_rows = [
                ("Algorithm", short_name, ACCENT_BLUE),
                ("Status", "Ready", TEXT_SECONDARY),
                ("Path Length", "—", TEXT_SECONDARY),
                ("Total Cost", "—", TEXT_SECONDARY),
                ("Nodes Explored", "—", TEXT_SECONDARY),
                ("Execution Time", "—", TEXT_SECONDARY),
            ]

        for label, value, color in metric_rows:
            self.screen.blit(self.font_label.render(label, True, TEXT_SECONDARY), (x, y))
            val_surf = self.font_value.render(value, True, color)
            self.screen.blit(val_surf, val_surf.get_rect(topright=(right_x, y)))
            y += 25
            pygame.draw.line(self.screen, DIVIDER_COLOR, (x, y - 5), (right_x, y - 5), 1)

        # Section 3: Environment Summary (preserved from Phase 1)
        y += 10
        self.screen.blit(
            self.font_section.render("ENVIRONMENT INFO", True, TEXT_PRIMARY),
            (x, y),
        )
        y += 24

        env_rows = [
            ("Robot Status", self.robot.status, ACCENT_BLUE),
            ("Start → Pickup", f"{self.grid.start_pos} → {self.grid.pickup_pos}", ACCENT_GREEN),
            ("Pickup → Dispatch", f"{self.grid.pickup_pos} → {self.grid.dispatch_pos}", ACCENT_ORANGE),
            ("Warehouse Grid", f"{self.grid.rows} × {self.grid.cols}", TEXT_PRIMARY),
            ("Obstacles / Racks", f"{self.grid.get_obstacle_count()} / {self.grid.get_rack_count()}", TEXT_PRIMARY),
        ]

        for label, value, color in env_rows:
            self.screen.blit(self.font_label.render(label, True, TEXT_SECONDARY), (x, y))
            val_surf = self.font_value.render(value, True, color)
            self.screen.blit(val_surf, val_surf.get_rect(topright=(right_x, y)))
            y += 24

        grid_label = (
            "Hide Grid Lines  [G]"
            if self.warehouse.show_grid_lines
            else "Show Grid Lines  [G]"
        )
        self._draw_button(self.toggle_grid_btn, grid_label, mouse_pos)

        # Render expanded dropdown list last so it floats cleanly above controls
        if self.dropdown_open:
            self._draw_dropdown_menu(mouse_pos)

    def _draw_dropdown_menu(self, mouse_pos: tuple[int, int]) -> None:
        """Render the floating dropdown menu items."""
        option_rects = self._get_dropdown_option_rects()
        menu_rect = pygame.Rect(
            self.dropdown_rect.x,
            self.dropdown_rect.bottom + 2,
            self.dropdown_rect.width,
            len(option_rects) * 32,
        )
        pygame.draw.rect(self.screen, PANEL_BG, menu_rect, border_radius=6)

        for idx, (opt_rect, (_, label, _)) in enumerate(zip(option_rects, ALGORITHM_OPTIONS)):
            is_selected = idx == self.selected_index
            is_hovered = opt_rect.collidepoint(mouse_pos)
            if is_selected or is_hovered:
                pygame.draw.rect(self.screen, ACCENT_BLUE_LIGHT, opt_rect, border_radius=4)
            color = ACCENT_BLUE if is_selected else TEXT_PRIMARY
            font = self.font_value if is_selected else self.font_label
            self.screen.blit(font.render(label, True, color), (opt_rect.x + 10, opt_rect.y + 8))

        pygame.draw.rect(self.screen, ACCENT_BLUE, menu_rect, width=1, border_radius=6)

    def _draw_button(
        self,
        rect: pygame.Rect,
        text: str,
        mouse_pos: tuple[int, int],
        primary: bool = False,
    ) -> None:
        """Draw a clean interactive button."""
        hovered = rect.collidepoint(mouse_pos)
        if primary:
            bg = ACCENT_BLUE_DARK if hovered else ACCENT_BLUE
            border = ACCENT_BLUE_DARK
            text_color = PANEL_BG
        else:
            bg = BUTTON_HOVER if hovered else BUTTON_BG
            border = ACCENT_BLUE if hovered else BORDER_COLOR
            text_color = ACCENT_BLUE if hovered else TEXT_PRIMARY

        pygame.draw.rect(self.screen, bg, rect, border_radius=7)
        pygame.draw.rect(self.screen, border, rect, width=1, border_radius=7)

        label = self.font_button.render(text, True, text_color)
        self.screen.blit(label, label.get_rect(center=rect.center))

    @staticmethod
    def _wrap_text(font: pygame.font.Font, text: str, max_width: int) -> list[str]:
        """Wrap text cleanly to fit within max_width pixels."""
        words = text.split()
        lines: list[str] = []
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if font.size(candidate)[0] <= max_width:
                current = candidate
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)
        return lines

    def run(self) -> None:
        """Run the main Pygame event and render loop with safe shutdown."""
        try:
            while self.running:
                self.handle_events()
                self.draw()
                self.clock.tick(FPS)
        finally:
            pygame.quit()


def main() -> int:
    """Application entry point."""
    app = GridBotApp()
    app.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
