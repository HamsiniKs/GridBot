"""
GridBot – Phase 3: Robot Simulation, Path Animation and Interactive Dashboard.

Coordinates the warehouse environment, AI search algorithms, time-based
robot animation (pickup and delivery), comparison dashboard, and Matplotlib charts.
"""

import sys
import pygame

from algorithms import ALGORITHM_OPTIONS, SearchResult, run_two_stage_search
from environment.grid import WarehouseGrid
from environment.robot import Robot
from environment.warehouse import WarehouseRenderer
from evaluation import ComparisonReport, compare_all_algorithms
from evaluation.metrics import format_cost, format_execution_time
from simulation import SimulationController, SimulationVisualizer

# Window configuration
WINDOW_WIDTH = 1260
WINDOW_HEIGHT = 800
FPS = 60

# Clean light UI color palette (consistent across Phases 1–3)
BG_COLOR = (244, 246, 249)          # Light grey background (#F4F6F9)
PANEL_BG = (255, 255, 255)          # White card/panel surface (#FFFFFF)
BORDER_COLOR = (220, 225, 232)      # Subtle panel border (#DCE1E8)
DIVIDER_COLOR = (238, 242, 246)     # Subtle row divider (#EEF2F6)
TEXT_PRIMARY = (31, 41, 55)         # Dark grey main text (#1F2937)
TEXT_SECONDARY = (107, 114, 128)    # Muted grey subtitle/labels (#6B7280)
TEXT_DISABLED = (156, 163, 175)     # Disabled button label (#9CA3AF)
ACCENT_BLUE = (37, 99, 235)         # Primary accent blue (#2563EB)
ACCENT_BLUE_DARK = (29, 78, 216)
ACCENT_BLUE_LIGHT = (239, 246, 255) # Soft blue fill (#EFF6FF)
ACCENT_BLUE_BORDER = (191, 219, 254)
ACCENT_GREEN = (22, 163, 74)        # Pickup / delivery success green (#16A34A)
ACCENT_GREEN_DARK = (21, 128, 61)
ACCENT_GREEN_LIGHT = (240, 253, 244)
ACCENT_GREEN_BORDER = (187, 247, 208)
ACCENT_ORANGE = (234, 88, 12)       # Dispatch / compare orange (#EA580C)
ACCENT_ORANGE_LIGHT = (255, 247, 237)
ACCENT_ORANGE_BORDER = (254, 215, 170)
ACCENT_RED = (220, 38, 38)          # Unreachable / error red (#DC2626)
BUTTON_BG = (248, 250, 252)
BUTTON_HOVER = (239, 246, 255)
BUTTON_DISABLED_BG = (243, 244, 246)
TABLE_HEADER_BG = (248, 250, 252)


class GridBotApp:
    """Coordinates Pygame UI, search execution, animation loop, and comparison."""

    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption("GridBot – Intelligent Warehouse Robot Simulation")

        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        self.clock = pygame.time.Clock()
        self.running = True

        # Initialize typography
        self.font_title = pygame.font.SysFont("segoeui", 22, bold=True)
        self.font_subtitle = pygame.font.SysFont("segoeui", 12)
        self.font_badge = pygame.font.SysFont("segoeui", 12, bold=True)
        self.font_section = pygame.font.SysFont("segoeui", 12, bold=True)
        self.font_panel_title = pygame.font.SysFont("segoeui", 16, bold=True)
        self.font_label = pygame.font.SysFont("segoeui", 12)
        self.font_value = pygame.font.SysFont("segoeui", 12, bold=True)
        self.font_small = pygame.font.SysFont("segoeui", 11)
        self.font_button = pygame.font.SysFont("segoeui", 12, bold=True)

        # Layout panels
        self.header_rect = pygame.Rect(0, 0, WINDOW_WIDTH, 68)
        self.main_panel_rect = pygame.Rect(16, 82, 860, 702)
        self.info_panel_rect = pygame.Rect(890, 82, 354, 702)

        # Warehouse canvas area inside main_panel_rect
        self.status_banner_rect = pygame.Rect(
            self.main_panel_rect.x + 18,
            self.main_panel_rect.y + 52,
            self.main_panel_rect.width - 36,
            28,
        )
        canvas_rect = pygame.Rect(
            self.main_panel_rect.x + 12,
            self.main_panel_rect.y + 84,
            self.main_panel_rect.width - 24,
            self.main_panel_rect.height - 128,
        )

        # Environment, simulation, and visualizer instances
        self.grid = WarehouseGrid(rows=14, cols=20)
        self.warehouse = WarehouseRenderer(self.grid, canvas_rect)
        self.robot = Robot(start_pos=self.grid.start_pos, direction="RIGHT")
        self.sim = SimulationController(self.grid, self.robot)
        self.sim_vis = SimulationVisualizer()

        # Algorithm selection & comparison state
        self.selected_index = 0
        self.dropdown_open = False
        self.active_view = "warehouse"  # "warehouse" or "comparison"
        self.current_result: SearchResult | None = None
        self.comparison_report: ComparisonReport | None = None
        self.comparison_row_rects: list[tuple[pygame.Rect, int]] = []

        # View switcher tabs inside main_panel_rect header
        self.warehouse_tab_btn = pygame.Rect(self.main_panel_rect.right - 318, 90, 140, 28)
        self.comparison_tab_btn = pygame.Rect(self.main_panel_rect.right - 170, 90, 154, 28)

        # Right-panel controls
        ctrl_x = self.info_panel_rect.x + 18
        ctrl_w = self.info_panel_rect.width - 36
        half_gap = 8
        half_w = (ctrl_w - half_gap) // 2

        self.dropdown_rect = pygame.Rect(ctrl_x, 114, ctrl_w, 32)
        self.run_btn = pygame.Rect(ctrl_x, 176, ctrl_w, 32)
        self.start_btn = pygame.Rect(ctrl_x, 214, half_w, 32)
        self.pause_btn = pygame.Rect(ctrl_x + half_w + half_gap, 214, half_w, 32)
        self.resume_btn = pygame.Rect(ctrl_x, 252, half_w, 32)
        self.reset_btn = pygame.Rect(ctrl_x + half_w + half_gap, 252, half_w, 32)

        speed_btn_w = 88
        self.speed_fast_btn = pygame.Rect(ctrl_x + ctrl_w - speed_btn_w, 290, speed_btn_w, 28)
        self.speed_normal_btn = pygame.Rect(
            self.speed_fast_btn.x - 6 - speed_btn_w, 290, speed_btn_w, 28
        )

        self.compare_btn = pygame.Rect(ctrl_x, 324, ctrl_w, 32)
        self.toggle_grid_btn = pygame.Rect(ctrl_x, 738, ctrl_w, 32)

    def handle_events(self) -> None:
        """Process window close, keyboard shortcuts, dropdowns, and buttons."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_g:
                    self.warehouse.toggle_grid_lines()
                elif event.key == pygame.K_r:
                    self.reset_all()
                elif event.key == pygame.K_SPACE:
                    if self.sim.state in ("MOVING_TO_PICKUP", "PICKING_UP", "MOVING_TO_DISPATCH"):
                        self.sim.pause()
                    elif self.sim.state == "PAUSED":
                        self.sim.resume()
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
                        self._apply_result(self.comparison_report.results[idx])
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
        elif self.start_btn.collidepoint(pos):
            self.start_simulation()
        elif self.pause_btn.collidepoint(pos):
            self.sim.pause()
        elif self.resume_btn.collidepoint(pos):
            self.sim.resume()
        elif self.reset_btn.collidepoint(pos):
            self.reset_all()
        elif self.speed_normal_btn.collidepoint(pos):
            self.sim.set_speed("Normal")
        elif self.speed_fast_btn.collidepoint(pos):
            self.sim.set_speed("Fast")
        elif self.compare_btn.collidepoint(pos):
            self.run_compare_all()
        elif self.toggle_grid_btn.collidepoint(pos):
            self.warehouse.toggle_grid_lines()
        elif self.active_view == "comparison" and self.comparison_report is not None:
            for row_rect, idx in self.comparison_row_rects:
                if row_rect.collidepoint(pos):
                    self.selected_index = idx
                    self._apply_result(self.comparison_report.results[idx])
                    self.active_view = "warehouse"
                    break

    def _get_dropdown_option_rects(self) -> list[pygame.Rect]:
        """Return pixel rectangles for each expanded dropdown item."""
        return [
            pygame.Rect(
                self.dropdown_rect.x,
                self.dropdown_rect.bottom + 2 + idx * 30,
                self.dropdown_rect.width,
                30,
            )
            for idx in range(len(ALGORITHM_OPTIONS))
        ]

    def _apply_result(self, result: SearchResult) -> None:
        """Load a search result into the simulation controller without starting motion."""
        self.current_result = result
        self.sim.load_route(result)

    def run_selected_algorithm(self) -> None:
        """Execute only the selected algorithm on the two-stage warehouse mission."""
        _, _, algo_fn = ALGORITHM_OPTIONS[self.selected_index]
        result = run_two_stage_search(algo_fn, self.grid)
        self._apply_result(result)
        self.active_view = "warehouse"

    def start_simulation(self) -> None:
        """Start robot animation along the calculated path (if valid)."""
        if self.sim.start():
            self.active_view = "warehouse"

    def run_compare_all(self) -> None:
        """Evaluate all four algorithms under identical conditions and show dashboard."""
        chart_area_w = self.main_panel_rect.width - 36
        chart_area_h = 330
        self.comparison_report = compare_all_algorithms(
            self.grid,
            two_stage=True,
            save_charts=True,
            chart_output_path="results/comparison_charts.png",
            chart_size=(chart_area_w, chart_area_h),
            render_chart_surface=True,
        )
        self._apply_result(self.comparison_report.results[self.selected_index])
        self.active_view = "comparison"

    def reset_all(self) -> None:
        """Reset robot, package, simulation, and calculated route/comparison state."""
        self.grid.reset()
        self.sim.reset()
        self.current_result = None
        self.comparison_report = None
        self.dropdown_open = False
        self.active_view = "warehouse"

    def update(self, dt: float) -> None:
        """Advance time-based simulation state."""
        self.sim.update(dt)

    def draw(self) -> None:
        """Render the complete application window."""
        self.screen.fill(BG_COLOR)
        self._draw_header()
        self._draw_main_panel()
        self._draw_info_panel()
        pygame.display.flip()

    def _draw_header(self) -> None:
        """Draw the top header with logo, title, subtitle, and simulation status indicator."""
        pygame.draw.rect(self.screen, PANEL_BG, self.header_rect)
        pygame.draw.line(
            self.screen,
            BORDER_COLOR,
            (0, self.header_rect.bottom - 1),
            (WINDOW_WIDTH, self.header_rect.bottom - 1),
            1,
        )

        # Simple GridBot robot icon emblem
        icon_rect = pygame.Rect(20, 14, 40, 40)
        pygame.draw.rect(self.screen, ACCENT_BLUE, icon_rect, border_radius=8)
        visor = pygame.Rect(27, 23, 26, 12)
        pygame.draw.rect(self.screen, PANEL_BG, visor, border_radius=4)
        pygame.draw.circle(self.screen, TEXT_PRIMARY, (34, 29), 2)
        pygame.draw.circle(self.screen, TEXT_PRIMARY, (46, 29), 2)

        # Title & subtitle
        self.screen.blit(self.font_title.render("GridBot", True, TEXT_PRIMARY), (74, 12))
        self.screen.blit(
            self.font_subtitle.render(
                "Intelligent Warehouse Robot Simulation", True, TEXT_SECONDARY
            ),
            (74, 40),
        )

        # Live simulation status indicator pill
        snap = self.sim.get_snapshot()
        status_label = f"Status: {snap.robot_status}"
        if self.sim.state == "DELIVERED":
            pill_bg, pill_border, pill_fg = ACCENT_GREEN_LIGHT, ACCENT_GREEN_BORDER, ACCENT_GREEN
        elif self.sim.state == "PAUSED":
            pill_bg, pill_border, pill_fg = (254, 249, 195), (253, 224, 71), (161, 98, 7)
        elif self.sim.state in ("MOVING_TO_PICKUP", "PICKING_UP", "MOVING_TO_DISPATCH"):
            pill_bg, pill_border, pill_fg = ACCENT_BLUE_LIGHT, ACCENT_BLUE_BORDER, ACCENT_BLUE
        elif self.current_result is not None and not self.current_result.found:
            pill_bg, pill_border, pill_fg = (254, 242, 242), (254, 202, 202), ACCENT_RED
        else:
            pill_bg, pill_border, pill_fg = BUTTON_BG, BORDER_COLOR, TEXT_PRIMARY

        badge_surf = self.font_badge.render(status_label, True, pill_fg)
        badge_w = badge_surf.get_width() + 28
        badge_rect = pygame.Rect(WINDOW_WIDTH - badge_w - 20, 18, badge_w, 32)
        pygame.draw.rect(self.screen, pill_bg, badge_rect, border_radius=16)
        pygame.draw.rect(self.screen, pill_border, badge_rect, width=1, border_radius=16)
        self.screen.blit(badge_surf, badge_surf.get_rect(center=badge_rect.center))

    def _draw_main_panel(self) -> None:
        """Draw the left workspace card (Warehouse View or Comparison & Charts View)."""
        pygame.draw.rect(self.screen, PANEL_BG, self.main_panel_rect, border_radius=10)
        pygame.draw.rect(
            self.screen, BORDER_COLOR, self.main_panel_rect, width=1, border_radius=10
        )

        panel_title = (
            "2D Warehouse Simulation"
            if self.active_view == "warehouse"
            else "Algorithm Comparison & Performance Dashboard"
        )
        self.screen.blit(
            self.font_panel_title.render(panel_title, True, TEXT_PRIMARY),
            (self.main_panel_rect.x + 18, self.main_panel_rect.y + 12),
        )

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
        """Draw a view switcher tab button."""
        bg = ACCENT_BLUE_LIGHT if active else BUTTON_BG
        border = ACCENT_BLUE if active else BORDER_COLOR
        fg = ACCENT_BLUE if active else TEXT_SECONDARY
        pygame.draw.rect(self.screen, bg, rect, border_radius=6)
        pygame.draw.rect(self.screen, border, rect, width=1, border_radius=6)
        text_surf = self.font_small.render(label, True, fg)
        self.screen.blit(text_surf, text_surf.get_rect(center=rect.center))

    def _draw_warehouse_content(self) -> None:
        """Draw live simulation banner, warehouse grid, path overlays, robot, and legend."""
        self.sim_vis.draw_status_banner(self.screen, self.status_banner_rect, self.sim)

        explored = self.current_result.explored_nodes if self.current_result else None
        path = self.current_result.path if self.current_result else None
        stage_paths = self.current_result.stage_paths if self.current_result else None
        package_at_pickup = self.sim.package_status == "Waiting at Pickup"

        self.warehouse.draw(
            self.screen,
            explored_cells=explored,
            path=path,
            stage_paths=stage_paths,
            package_at_pickup=package_at_pickup,
        )
        self.sim_vis.draw_station_package_badges(self.screen, self.warehouse, self.sim)
        self.robot.draw(
            self.screen,
            self.warehouse.origin_x,
            self.warehouse.origin_y,
            self.warehouse.cell_size,
        )

        # Bottom color legend strip
        legend_y = self.main_panel_rect.bottom - 28
        pygame.draw.line(
            self.screen,
            DIVIDER_COLOR,
            (self.main_panel_rect.x + 16, legend_y - 9),
            (self.main_panel_rect.right - 16, legend_y - 9),
            1,
        )

        legend_items = [
            ("Walkable", (248, 250, 252), (148, 163, 184)),
            ("Rack", (100, 116, 139), (71, 85, 105)),
            ("Obstacle", (250, 204, 21), (71, 85, 105)),
            ("Robot", (37, 99, 235), (29, 78, 216)),
            ("Pickup", (220, 252, 231), (22, 163, 74)),
            ("Dispatch", (255, 237, 213), (234, 88, 12)),
            ("Explored", (254, 243, 199), (252, 211, 77)),
            ("Leg 1 Path", (37, 99, 235), (37, 99, 235)),
            ("Leg 2 Path", (79, 70, 229), (79, 70, 229)),
        ]

        lx = self.main_panel_rect.x + 18
        for name, fill, border in legend_items:
            swatch = pygame.Rect(lx, legend_y, 12, 12)
            pygame.draw.rect(self.screen, fill, swatch, border_radius=3)
            pygame.draw.rect(self.screen, border, swatch, width=1, border_radius=3)
            txt = self.font_small.render(name, True, TEXT_PRIMARY)
            self.screen.blit(txt, (lx + 16, legend_y - 2))
            lx += 16 + txt.get_width() + 12

    def _draw_comparison_content(self) -> None:
        """Draw comparison table, BEST ALGORITHM ANALYSIS, and 4 Matplotlib charts."""
        self.comparison_row_rects = []
        x = self.main_panel_rect.x + 18
        w = self.main_panel_rect.width - 36

        if self.comparison_report is None:
            empty_box = pygame.Rect(x, self.main_panel_rect.y + 84, w, 160)
            pygame.draw.rect(self.screen, BUTTON_BG, empty_box, border_radius=8)
            pygame.draw.rect(self.screen, BORDER_COLOR, empty_box, width=1, border_radius=8)
            msg1 = self.font_panel_title.render("No Comparison Results Yet", True, TEXT_PRIMARY)
            msg2 = self.font_label.render(
                "Click Compare All Algorithms to run BFS, DFS, UCS, and A* and view metrics & charts.",
                True,
                TEXT_SECONDARY,
            )
            self.screen.blit(msg1, msg1.get_rect(center=(empty_box.centerx, empty_box.centery - 14)))
            self.screen.blit(msg2, msg2.get_rect(center=(empty_box.centerx, empty_box.centery + 14)))
            return

        # 1. Comparison Table
        y = self.main_panel_rect.y + 54
        self.screen.blit(
            self.font_section.render(
                "COMPARISON TABLE  (Click a row to load & simulate that algorithm)",
                True,
                TEXT_PRIMARY,
            ),
            (x, y),
        )
        y += 20

        col_specs = [
            ("Algorithm", 110),
            ("Path Length", 115),
            ("Total Cost", 115),
            ("Nodes Explored", 140),
            ("Execution Time", 150),
            ("Status", w - 630),
        ]

        header_rect = pygame.Rect(x, y, w, 26)
        pygame.draw.rect(self.screen, TABLE_HEADER_BG, header_rect, border_radius=4)
        pygame.draw.rect(self.screen, BORDER_COLOR, header_rect, width=1, border_radius=4)

        cx = x + 12
        for col_name, col_w in col_specs:
            self.screen.blit(self.font_value.render(col_name, True, TEXT_SECONDARY), (cx, y + 5))
            cx += col_w
        y += 28

        winner_name = self.comparison_report.analysis.recommended_algorithm
        mouse_pos = pygame.mouse.get_pos()

        for idx, row_data in enumerate(self.comparison_report.table_rows):
            row_rect = pygame.Rect(x, y, w, 26)
            self.comparison_row_rects.append((row_rect, idx))

            is_winner = row_data["Algorithm"] == winner_name
            hovered = row_rect.collidepoint(mouse_pos)
            row_bg = (
                ACCENT_GREEN_LIGHT
                if is_winner
                else (BUTTON_HOVER if hovered else PANEL_BG)
            )
            pygame.draw.rect(self.screen, row_bg, row_rect)
            pygame.draw.line(
                self.screen, DIVIDER_COLOR, (x, row_rect.bottom), (x + w, row_rect.bottom), 1
            )

            cx = x + 12
            for col_name, col_w in col_specs:
                val = row_data[col_name]
                color = TEXT_PRIMARY
                if col_name == "Status":
                    color = ACCENT_GREEN if val == "Path Found" else ACCENT_RED
                elif col_name == "Algorithm" and is_winner:
                    color = ACCENT_GREEN
                font = self.font_value if col_name in ("Algorithm", "Status") else self.font_label
                self.screen.blit(font.render(val, True, color), (cx, y + 5))
                cx += col_w
            y += 26

        # 2. BEST ALGORITHM ANALYSIS
        y += 10
        self.screen.blit(
            self.font_section.render("BEST ALGORITHM ANALYSIS", True, TEXT_PRIMARY),
            (x, y),
        )
        y += 20

        analysis = self.comparison_report.analysis
        analysis_box = pygame.Rect(x, y, w, 102)
        box_bg = ACCENT_GREEN_LIGHT if analysis.recommended_algorithm else (254, 242, 242)
        box_border = ACCENT_GREEN_BORDER if analysis.recommended_algorithm else (254, 202, 202)
        headline_color = ACCENT_GREEN if analysis.recommended_algorithm else ACCENT_RED

        pygame.draw.rect(self.screen, box_bg, analysis_box, border_radius=8)
        pygame.draw.rect(self.screen, box_border, analysis_box, width=1, border_radius=8)

        ay = analysis_box.y + 8
        self.screen.blit(
            self.font_panel_title.render(analysis.headline, True, headline_color),
            (x + 12, ay),
        )
        ay += 23

        for line in self._wrap_text(self.font_label, analysis.explanation, w - 24):
            self.screen.blit(self.font_label.render(line, True, TEXT_PRIMARY), (x + 12, ay))
            ay += 16

        ay += 2
        for line in self._wrap_text(self.font_small, analysis.tradeoffs, w - 24):
            self.screen.blit(self.font_small.render(line, True, TEXT_SECONDARY), (x + 12, ay))
            ay += 15

        # 3. 2x2 Matplotlib Comparison Charts
        chart_y = analysis_box.bottom + 10
        if self.comparison_report.chart_surface is not None:
            chart_frame = pygame.Rect(x, chart_y, w, 332)
            pygame.draw.rect(self.screen, PANEL_BG, chart_frame, border_radius=6)
            pygame.draw.rect(self.screen, BORDER_COLOR, chart_frame, width=1, border_radius=6)
            self.screen.blit(self.comparison_report.chart_surface, (x + 1, chart_y + 1))

    def _draw_info_panel(self) -> None:
        """Draw the right-hand algorithm selection, simulation controls, robot & metrics info."""
        pygame.draw.rect(self.screen, PANEL_BG, self.info_panel_rect, border_radius=10)
        pygame.draw.rect(self.screen, BORDER_COLOR, self.info_panel_rect, width=1, border_radius=10)

        x = self.info_panel_rect.x + 18
        right_x = self.info_panel_rect.right - 18
        mouse_pos = pygame.mouse.get_pos()

        # 1. ALGORITHM SELECTION
        self.screen.blit(
            self.font_section.render("ALGORITHM SELECTION", True, TEXT_PRIMARY),
            (x, self.info_panel_rect.y + 12),
        )

        dd_hovered = self.dropdown_rect.collidepoint(mouse_pos)
        dd_border = ACCENT_BLUE if (self.dropdown_open or dd_hovered) else BORDER_COLOR
        pygame.draw.rect(self.screen, PANEL_BG, self.dropdown_rect, border_radius=6)
        pygame.draw.rect(self.screen, dd_border, self.dropdown_rect, width=1, border_radius=6)

        selected_short, selected_label, _ = ALGORITHM_OPTIONS[self.selected_index]
        self.screen.blit(
            self.font_value.render(selected_label, True, TEXT_PRIMARY),
            (self.dropdown_rect.x + 10, self.dropdown_rect.y + 8),
        )

        cx = self.dropdown_rect.right - 16
        cy = self.dropdown_rect.centery
        chevron = (
            [(cx - 4, cy + 2), (cx + 4, cy + 2), (cx, cy - 3)]
            if self.dropdown_open
            else [(cx - 4, cy - 2), (cx + 4, cy - 2), (cx, cy + 3)]
        )
        pygame.draw.polygon(self.screen, TEXT_SECONDARY, chevron)

        # 2. SIMULATION CONTROLS
        self.screen.blit(
            self.font_section.render("SIMULATION CONTROLS", True, TEXT_PRIMARY),
            (x, 154),
        )

        can_start = self.sim.can_start() and self.sim.state in ("IDLE", "DELIVERED")
        can_pause = self.sim.state in ("MOVING_TO_PICKUP", "PICKING_UP", "MOVING_TO_DISPATCH")
        can_resume = self.sim.state == "PAUSED"

        self._draw_button(self.run_btn, "Run Selected Algorithm", mouse_pos, style="primary")
        self._draw_button(
            self.start_btn, "Start Simulation", mouse_pos, style="green", enabled=can_start
        )
        self._draw_button(self.pause_btn, "Pause", mouse_pos, enabled=can_pause)
        self._draw_button(self.resume_btn, "Resume", mouse_pos, enabled=can_resume)
        self._draw_button(self.reset_btn, "Reset", mouse_pos)

        # Speed setting row
        self.screen.blit(self.font_label.render("Movement Speed:", True, TEXT_SECONDARY), (x, 296))
        self._draw_speed_button(
            self.speed_normal_btn, "Normal", active=(self.sim.speed_mode == "Normal")
        )
        self._draw_speed_button(
            self.speed_fast_btn, "Fast", active=(self.sim.speed_mode == "Fast")
        )

        self._draw_button(
            self.compare_btn, "Compare All Algorithms", mouse_pos, style="orange"
        )

        # 3. ROBOT INFORMATION
        y = 368
        pygame.draw.line(self.screen, DIVIDER_COLOR, (x, y), (right_x, y), 1)
        y += 10
        self.screen.blit(
            self.font_section.render("ROBOT INFORMATION", True, TEXT_PRIMARY),
            (x, y),
        )
        y += 22

        snap = self.sim.get_snapshot()
        pkg_color = (
            ACCENT_GREEN
            if snap.package_status in ("Picked Up", "Delivered")
            else TEXT_PRIMARY
        )
        robot_rows = [
            ("Current Position", f"{self.robot.position}", TEXT_PRIMARY),
            ("Robot Status", snap.robot_status, ACCENT_BLUE),
            ("Selected Algorithm", selected_short, TEXT_PRIMARY),
            ("Current Destination", snap.current_destination, TEXT_PRIMARY),
            ("Package Status", snap.package_status, pkg_color),
        ]

        for label, value, color in robot_rows:
            self.screen.blit(self.font_label.render(label, True, TEXT_SECONDARY), (x, y))
            val_surf = self.font_value.render(value, True, color)
            self.screen.blit(val_surf, val_surf.get_rect(topright=(right_x, y)))
            y += 23
            pygame.draw.line(self.screen, DIVIDER_COLOR, (x, y - 4), (right_x, y - 4), 1)

        # 4. PERFORMANCE INFORMATION
        y += 8
        self.screen.blit(
            self.font_section.render("PERFORMANCE INFORMATION", True, TEXT_PRIMARY),
            (x, y),
        )
        y += 22

        if self.current_result is not None:
            res = self.current_result
            leg_text = "—"
            if res.leg_metrics is not None and res.found:
                m1, m2 = res.leg_metrics
                leg_text = f"{m1.path_length} + {m2.path_length} moves"
            delivery_color = (
                ACCENT_GREEN
                if snap.package_status == "Delivered"
                else (ACCENT_RED if not res.found else ACCENT_BLUE)
            )
            delivery_val = snap.package_status if res.found else "No Valid Path"

            perf_rows = [
                ("Path Length", f"{res.path_length} moves" if res.found else "N/A", TEXT_PRIMARY),
                ("Leg 1 + Leg 2", leg_text, TEXT_SECONDARY),
                ("Total Movement Cost", format_cost(res.total_cost), TEXT_PRIMARY),
                ("Nodes Explored", str(res.nodes_explored), TEXT_PRIMARY),
                ("Execution Time", format_execution_time(res.execution_time), TEXT_PRIMARY),
                ("Delivery Status", delivery_val, delivery_color),
            ]
        else:
            perf_rows = [
                ("Path Length", "—", TEXT_SECONDARY),
                ("Leg 1 + Leg 2", "—", TEXT_SECONDARY),
                ("Total Movement Cost", "—", TEXT_SECONDARY),
                ("Nodes Explored", "—", TEXT_SECONDARY),
                ("Execution Time", "—", TEXT_SECONDARY),
                ("Delivery Status", "Not Started", TEXT_SECONDARY),
            ]

        for label, value, color in perf_rows:
            self.screen.blit(self.font_label.render(label, True, TEXT_SECONDARY), (x, y))
            val_surf = self.font_value.render(value, True, color)
            self.screen.blit(val_surf, val_surf.get_rect(topright=(right_x, y)))
            y += 23
            pygame.draw.line(self.screen, DIVIDER_COLOR, (x, y - 4), (right_x, y - 4), 1)

        grid_label = (
            "Hide Grid Lines  [G]"
            if self.warehouse.show_grid_lines
            else "Show Grid Lines  [G]"
        )
        self._draw_button(self.toggle_grid_btn, grid_label, mouse_pos)

        # Render expanded dropdown list last so it floats cleanly above controls
        if self.dropdown_open:
            self._draw_dropdown_menu(mouse_pos)

    def _draw_speed_button(self, rect: pygame.Rect, label: str, active: bool) -> None:
        """Draw a speed toggle button ('Normal' or 'Fast')."""
        bg = ACCENT_BLUE_LIGHT if active else BUTTON_BG
        border = ACCENT_BLUE if active else BORDER_COLOR
        fg = ACCENT_BLUE if active else TEXT_SECONDARY
        pygame.draw.rect(self.screen, bg, rect, border_radius=6)
        pygame.draw.rect(self.screen, border, rect, width=1, border_radius=6)
        txt = self.font_small.render(label, True, fg)
        self.screen.blit(txt, txt.get_rect(center=rect.center))

    def _draw_dropdown_menu(self, mouse_pos: tuple[int, int]) -> None:
        """Render the floating algorithm dropdown menu items."""
        option_rects = self._get_dropdown_option_rects()
        menu_rect = pygame.Rect(
            self.dropdown_rect.x,
            self.dropdown_rect.bottom + 2,
            self.dropdown_rect.width,
            len(option_rects) * 30,
        )
        pygame.draw.rect(self.screen, PANEL_BG, menu_rect, border_radius=6)

        for idx, (opt_rect, (_, label, _)) in enumerate(zip(option_rects, ALGORITHM_OPTIONS)):
            is_selected = idx == self.selected_index
            is_hovered = opt_rect.collidepoint(mouse_pos)
            if is_selected or is_hovered:
                pygame.draw.rect(self.screen, ACCENT_BLUE_LIGHT, opt_rect, border_radius=4)
            color = ACCENT_BLUE if is_selected else TEXT_PRIMARY
            font = self.font_value if is_selected else self.font_label
            self.screen.blit(font.render(label, True, color), (opt_rect.x + 10, opt_rect.y + 7))

        pygame.draw.rect(self.screen, ACCENT_BLUE, menu_rect, width=1, border_radius=6)

    def _draw_button(
        self,
        rect: pygame.Rect,
        text: str,
        mouse_pos: tuple[int, int],
        style: str = "default",
        enabled: bool = True,
    ) -> None:
        """Draw a styled interactive button."""
        hovered = enabled and rect.collidepoint(mouse_pos)

        if not enabled:
            bg = BUTTON_DISABLED_BG
            border = BORDER_COLOR
            text_color = TEXT_DISABLED
        elif style == "primary":
            bg = ACCENT_BLUE_DARK if hovered else ACCENT_BLUE
            border = ACCENT_BLUE_DARK
            text_color = PANEL_BG
        elif style == "green":
            bg = ACCENT_GREEN_DARK if hovered else ACCENT_GREEN
            border = ACCENT_GREEN_DARK
            text_color = PANEL_BG
        elif style == "orange":
            bg = (255, 237, 213) if hovered else ACCENT_ORANGE_LIGHT
            border = ACCENT_ORANGE
            text_color = ACCENT_ORANGE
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
        """Run the main Pygame event, update, and render loop with safe shutdown."""
        try:
            while self.running:
                dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
                self.handle_events()
                self.update(dt)
                self.draw()
        finally:
            pygame.quit()


def main() -> int:
    """Application entry point."""
    app = GridBotApp()
    app.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
