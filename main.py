"""
GridBot – Industrial Warehouse Fleet & AI Pathfinding Dashboard.

Coordinates the refined Inter-styled dashboard, dynamic Start/Pickup/Dispatch
position selection, AI search algorithms, AGV-01 animation, and 4-chart comparison.
"""

import math
import sys
import pygame

from algorithms import ALGORITHM_OPTIONS, SearchResult, run_two_stage_search
from environment.fonts import get_font
from environment.grid import WarehouseGrid
from environment.robot import Robot
from environment.warehouse import WarehouseRenderer
from evaluation import ComparisonReport, compare_all_algorithms
from evaluation.metrics import format_cost, format_execution_time
from simulation import SPEED_SETTINGS, SimulationController, SimulationVisualizer

# Responsive window configuration
DEFAULT_WIDTH = 1340
DEFAULT_HEIGHT = 860
MIN_WIDTH = 1120
MIN_HEIGHT = 720
FPS = 60

# Refined industrial palette (Section 6)
BG_MAIN = (244, 246, 245)           # #F4F6F5 Main background
PANEL_BG = (255, 255, 255)          # #FFFFFF Cards
FLOOR_BG = (250, 251, 250)          # Subtle sub-card surface
SHADOW_COLOR = (229, 234, 232)      # Restrained card shadow
BORDER_COLOR = (225, 231, 229)      # #E1E7E5 Borders
DIVIDER_COLOR = (234, 238, 237)     # Internal row separators
DARK_TEXT = (38, 52, 59)            # #26343B Dark text
SECONDARY_TEXT = (104, 119, 128)    # #687780 Secondary text
TEXT_DISABLED = (160, 170, 175)
PRIMARY_BLUE = (40, 106, 145)       # #286A91 Primary blue
PRIMARY_BLUE_DARK = (31, 84, 116)
PRIMARY_BLUE_SOFT = (233, 241, 246)
PRIMARY_BLUE_BORDER = (183, 209, 224)
SUCCESS_GREEN = (67, 134, 106)      # #43866A Success green
SUCCESS_GREEN_DARK = (53, 109, 86)
SUCCESS_GREEN_SOFT = (234, 243, 239)
SUCCESS_GREEN_BORDER = (176, 207, 192)
WARNING_AMBER = (211, 154, 66)      # #D39A42 Warning / dispatch amber
WARNING_AMBER_SOFT = (249, 241, 228)
WARNING_AMBER_BORDER = (229, 199, 148)
RACK_GREY = (137, 150, 154)         # #89969A Rack grey
ERROR_RED = (176, 56, 56)
ERROR_SOFT = (250, 237, 237)
ERROR_BORDER = (229, 180, 180)
BUTTON_BG = (248, 250, 249)
BUTTON_HOVER = (233, 241, 246)
BUTTON_DISABLED = (242, 244, 243)


class GridBotApp:
    """Coordinates the polished Pygame fleet dashboard, position selection, and simulation."""

    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption("GridBot – Warehouse Fleet & AI Pathfinding Dashboard")

        self.width = DEFAULT_WIDTH
        self.height = DEFAULT_HEIGHT
        self.screen = pygame.display.set_mode((self.width, self.height), pygame.RESIZABLE)
        self.clock = pygame.time.Clock()
        self.running = True

        # Inter typography hierarchy (Section 1)
        self.font_brand = get_font("semibold", 18)
        self.font_panel_title = get_font("semibold", 15)
        self.font_heading = get_font("semibold", 12)
        self.font_metric_val = get_font("semibold", 14)
        self.font_kpi = get_font("semibold", 18)
        self.font_value = get_font("semibold", 12)
        self.font_label = get_font("medium", 12)
        self.font_button = get_font("medium", 12)
        self.font_small_med = get_font("medium", 11)
        self.font_desc = get_font("regular", 12)
        self.font_small = get_font("regular", 11)

        # Core environment, AGV, and simulation controller
        self.grid = WarehouseGrid(rows=14, cols=20)
        self.robot = Robot(start_pos=self.grid.start_pos, direction="RIGHT", robot_id="AGV-01")
        self.sim = SimulationController(self.grid, self.robot)
        self.sim_vis = SimulationVisualizer()

        # Interactive dashboard state
        self.selected_index = 0
        self.dropdown_open = False
        self.settings_open = False
        self.active_view = "warehouse"  # "warehouse" or "comparison"
        self.current_result: SearchResult | None = None
        self.comparison_report: ComparisonReport | None = None
        self.comparison_row_rects: list[tuple[pygame.Rect, int]] = []

        # Dynamic position selection state (Section 10)
        self.selection_mode: str | None = None  # None | "start" | "pickup" | "dispatch"
        self.selection_notice: tuple[str, str] | None = None  # (kind, message)

        # Fleet metrics
        self.completed_deliveries = 0
        self._counted_current_delivery = False
        self.battery_percent = 98.0
        self._last_robot_cell = self.robot.position

        self.warehouse = WarehouseRenderer(self.grid, pygame.Rect(0, 0, 800, 540))
        self._compute_layout()

    def _compute_layout(self) -> None:
        """Compute responsive rects cleanly for both normal (1340x860) and compact (1120x720)."""
        w = self.width
        h = self.height
        compact = h < 790

        self.header_rect = pygame.Rect(0, 0, w, 56)
        self.settings_btn = pygame.Rect(w - 46, 13, 30, 30)
        self.settings_popover_rect = pygame.Rect(w - 284, 62, 270, 184)
        self.popover_grid_btn = pygame.Rect(self.settings_popover_rect.x + 14, 114, 242, 28)
        self.popover_speed_btn = pygame.Rect(self.settings_popover_rect.x + 14, 148, 242, 28)
        self.popover_restore_btn = pygame.Rect(self.settings_popover_rect.x + 14, 182, 242, 28)

        sidebar_w = max(314, min(368, int(w * 0.27)))
        self.sidebar_rect = pygame.Rect(14, 68, sidebar_w, h - 82)

        main_x = self.sidebar_rect.right + 14
        main_w = w - main_x - 14
        self.main_panel_rect = pygame.Rect(main_x, 68, main_w, h - 82)

        # Left sidebar stacked cards
        sx = self.sidebar_rect.x
        sw = self.sidebar_rect.width
        sy = self.sidebar_rect.y
        gap = 8 if compact else 10

        ops_h = 72 if compact else 82
        fleet_h = 176 if compact else 192
        ctrl_h = 122 if compact else 140

        self.ops_card_rect = pygame.Rect(sx, sy, sw, ops_h)
        self.fleet_card_rect = pygame.Rect(sx, self.ops_card_rect.bottom + gap, sw, fleet_h)
        self.controls_card_rect = pygame.Rect(sx, self.fleet_card_rect.bottom + gap, sw, ctrl_h)
        path_h = self.sidebar_rect.bottom - (self.controls_card_rect.bottom + gap)
        self.pathfinding_card_rect = pygame.Rect(
            sx, self.controls_card_rect.bottom + gap, sw, path_h
        )

        # Mission controls buttons (2-column grid + speed toggle)
        cx = self.controls_card_rect.x + 14
        cw = sw - 28
        half_gap = 8
        half_w = (cw - half_gap) // 2
        btn_h = 27 if compact else 30
        row_gap = 5 if compact else 6
        cy = self.controls_card_rect.y + (28 if compact else 32)

        self.start_btn = pygame.Rect(cx, cy, half_w, btn_h)
        self.pause_btn = pygame.Rect(cx + half_w + half_gap, cy, half_w, btn_h)
        self.resume_btn = pygame.Rect(cx, cy + btn_h + row_gap, half_w, btn_h)
        self.reset_btn = pygame.Rect(cx + half_w + half_gap, cy + btn_h + row_gap, half_w, btn_h)

        spd_w = 78
        spd_h = 25 if compact else 28
        spd_y = self.resume_btn.bottom + (6 if compact else 8)
        self.speed_fast_btn = pygame.Rect(cx + cw - spd_w, spd_y, spd_w, spd_h)
        self.speed_normal_btn = pygame.Rect(self.speed_fast_btn.x - 6 - spd_w, spd_y, spd_w, spd_h)

        # Pathfinding & dynamic position selection controls inside Card 4
        px = self.pathfinding_card_rect.x + 14
        pw = sw - 28
        py = self.pathfinding_card_rect.y + (30 if compact else 34)
        pos_btn_h = 25 if compact else 28
        pos_gap = 4 if compact else 6

        self.cancel_selection_btn = pygame.Rect(
            self.pathfinding_card_rect.right - 122,
            self.pathfinding_card_rect.y + 6,
            108,
            21,
        )
        self.set_start_btn = pygame.Rect(px, py, pw, pos_btn_h)
        self.set_pickup_btn = pygame.Rect(px, self.set_start_btn.bottom + pos_gap, pw, pos_btn_h)
        self.set_dispatch_btn = pygame.Rect(px, self.set_pickup_btn.bottom + pos_gap, pw, pos_btn_h)

        # Dropdown & action buttons positioned cleanly below position buttons
        act_btn_h = 28 if compact else 32
        act_gap = 6 if compact else 8
        dd_y = self.set_dispatch_btn.bottom + (10 if compact else 14)

        self.dropdown_rect = pygame.Rect(px, dd_y, pw, act_btn_h)
        self.run_btn = pygame.Rect(px, self.dropdown_rect.bottom + act_gap, pw, act_btn_h)
        self.compare_btn = pygame.Rect(px, self.run_btn.bottom + act_gap, pw, act_btn_h)

        # Main area toolbar & floor plan layout
        mx = self.main_panel_rect.x
        my = self.main_panel_rect.y
        mw = self.main_panel_rect.width

        self.toolbar_rect = pygame.Rect(mx, my, mw, 46)
        self.reset_view_btn = pygame.Rect(mx + mw - 92, my + 9, 78, 28)
        self.grid_toggle_btn = pygame.Rect(self.reset_view_btn.x - 74, my + 9, 68, 28)
        self.zoom_in_btn = pygame.Rect(self.grid_toggle_btn.x - 36, my + 9, 28, 28)
        self.zoom_out_btn = pygame.Rect(self.zoom_in_btn.x - 70, my + 9, 28, 28)

        self.comparison_tab_btn = pygame.Rect(self.zoom_out_btn.x - 156, my + 9, 144, 28)
        self.warehouse_tab_btn = pygame.Rect(self.comparison_tab_btn.x - 104, my + 9, 98, 28)

        self.status_banner_rect = pygame.Rect(mx + 14, my + 54, mw - 28, 28)
        self.legend_bar_rect = pygame.Rect(mx + 14, self.main_panel_rect.bottom - 30, mw - 28, 22)
        self.telemetry_bar_rect = pygame.Rect(
            mx + 14, self.legend_bar_rect.top - 62, mw - 28, 54
        )

        canvas_rect = pygame.Rect(
            mx + 10,
            self.status_banner_rect.bottom + 6,
            mw - 20,
            self.telemetry_bar_rect.top - (self.status_banner_rect.bottom + 12),
        )
        self.warehouse.update_area(canvas_rect)

    def handle_events(self) -> None:
        """Process window close, resize, keyboard shortcuts, and mouse clicks."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            elif event.type == pygame.VIDEORESIZE:
                new_w = max(MIN_WIDTH, event.w)
                new_h = max(MIN_HEIGHT, event.h)
                if (new_w, new_h) != (self.width, self.height):
                    self.width, self.height = new_w, new_h
                    self.screen = pygame.display.set_mode(
                        (self.width, self.height), pygame.RESIZABLE
                    )
                    self._compute_layout()
                    if self.comparison_report is not None:
                        self._refresh_comparison_chart_surface()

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
                    self.settings_open = False
                    if self.selection_mode is not None:
                        self.cancel_position_selection()

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self._handle_left_click(event.pos)

    def _handle_left_click(self, pos: tuple[int, int]) -> None:
        """Handle mouse clicks with proper layering and dynamic map placement."""
        if self.settings_open:
            if self.popover_grid_btn.collidepoint(pos):
                self.warehouse.toggle_grid_lines()
                return
            if self.popover_speed_btn.collidepoint(pos):
                self.sim.set_speed("Fast" if self.sim.speed_mode == "Normal" else "Normal")
                return
            if self.popover_restore_btn.collidepoint(pos):
                self.restore_default_positions()
                self.settings_open = False
                return
            if self.settings_popover_rect.collidepoint(pos):
                return
            self.settings_open = False
            if self.settings_btn.collidepoint(pos):
                return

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

        if self.settings_btn.collidepoint(pos):
            self.settings_open = True
            return
        if self.dropdown_rect.collidepoint(pos):
            self.dropdown_open = True
            return

        # Position selection buttons + cancel
        if self.selection_mode is not None and self.cancel_selection_btn.collidepoint(pos):
            self.cancel_position_selection()
            return
        if self.set_start_btn.collidepoint(pos):
            self.activate_position_selection("start")
            return
        if self.set_pickup_btn.collidepoint(pos):
            self.activate_position_selection("pickup")
            return
        if self.set_dispatch_btn.collidepoint(pos):
            self.activate_position_selection("dispatch")
            return

        # Clicking on warehouse floor plan while a position selection mode is active
        if (
            self.selection_mode is not None
            and self.active_view == "warehouse"
            and self.warehouse.area_rect.collidepoint(pos)
        ):
            self.handle_map_position_click(pos)
            return

        # Toolbar & view tabs
        if self.warehouse_tab_btn.collidepoint(pos):
            self.active_view = "warehouse"
        elif self.comparison_tab_btn.collidepoint(pos):
            self.active_view = "comparison"
        elif self.active_view == "warehouse" and self.zoom_in_btn.collidepoint(pos):
            self.warehouse.zoom_in()
        elif self.active_view == "warehouse" and self.zoom_out_btn.collidepoint(pos):
            self.warehouse.zoom_out()
        elif self.active_view == "warehouse" and self.grid_toggle_btn.collidepoint(pos):
            self.warehouse.toggle_grid_lines()
        elif self.active_view == "warehouse" and self.reset_view_btn.collidepoint(pos):
            self.warehouse.reset_view()

        # Sidebar controls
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

        # Clickable comparison table rows
        elif self.active_view == "comparison" and self.comparison_report is not None:
            for row_rect, idx in self.comparison_row_rects:
                if row_rect.collidepoint(pos):
                    self.selected_index = idx
                    self._apply_result(self.comparison_report.results[idx])
                    self.active_view = "warehouse"
                    break

    def activate_position_selection(self, mode: str) -> None:
        """Activate interactive map placement mode for start, pickup, or dispatch."""
        if self.selection_mode == mode:
            self.cancel_position_selection()
            return

        self.selection_mode = mode
        self.active_view = "warehouse"
        prompts = {
            "start": "Click any valid walkable cell on the floor plan to set Robot Start Position.",
            "pickup": "Click any valid walkable cell on the floor plan to set Package Pickup Position.",
            "dispatch": "Click any valid walkable cell on the floor plan to set Dispatch Station.",
        }
        self.selection_notice = ("info", prompts[mode])

    def cancel_position_selection(self) -> None:
        """Exit active position selection mode without changing grid positions."""
        self.selection_mode = None
        self.selection_notice = None

    def handle_map_position_click(self, pixel_pos: tuple[int, int]) -> bool:
        """Process a floor-plan click during active position selection."""
        if self.selection_mode is None:
            return False

        cell = self.warehouse.pixel_to_grid(pixel_pos)
        if cell is None:
            self.selection_notice = (
                "error",
                "Invalid location: click inside the warehouse grid boundaries.",
            )
            return False

        return self.set_station_position(self.selection_mode, cell)

    def set_station_position(self, role: str, cell: tuple[int, int]) -> bool:
        """Validate and apply a new Start, Pickup, or Dispatch grid position."""
        old_pos = {
            "start": self.grid.start_pos,
            "pickup": self.grid.pickup_pos,
            "dispatch": self.grid.dispatch_pos,
        }.get(role)

        ok, msg = self.grid.set_station_position(role, cell)
        if not ok:
            self.selection_notice = ("error", msg)
            return False

        # Clear outdated paths & comparison whenever a station coordinate changes
        if cell != old_pos or self.sim.state != "IDLE":
            self.current_result = None
            self.comparison_report = None
            self.sim.reset()
            self._counted_current_delivery = False

        if role == "start":
            self.robot.start_pos = self.grid.start_pos
            self.robot.reset()
            self._last_robot_cell = self.robot.position

        self.selection_mode = None
        self.selection_notice = ("success", msg)
        return True

    def restore_default_positions(self) -> None:
        """Restore default Phase 1 warehouse layout and station coordinates."""
        self.grid.start_pos = (1, 1)
        self.grid.pickup_pos = (6, 18)
        self.grid.dispatch_pos = (12, 2)
        self.grid.build_default_layout()
        self.robot.start_pos = self.grid.start_pos
        self.reset_all()
        self.selection_notice = ("info", "Restored default Start (1, 1), Pickup (6, 18), and Dispatch (12, 2).")

    def _get_dropdown_option_rects(self) -> list[pygame.Rect]:
        """Return floating dropdown menu item rects (opens upward near bottom edge)."""
        item_h = 28
        total_h = len(ALGORITHM_OPTIONS) * item_h
        open_upward = self.dropdown_rect.bottom + total_h + 8 > self.height
        return [
            pygame.Rect(
                self.dropdown_rect.x,
                (
                    self.dropdown_rect.top - 2 - total_h + idx * item_h
                    if open_upward
                    else self.dropdown_rect.bottom + 2 + idx * item_h
                ),
                self.dropdown_rect.width,
                item_h,
            )
            for idx in range(len(ALGORITHM_OPTIONS))
        ]

    def _apply_result(self, result: SearchResult) -> None:
        """Load a search result onto the simulation controller without starting motion."""
        self.selection_mode = None
        self.selection_notice = None
        self.current_result = result
        self._counted_current_delivery = False
        self.robot.start_pos = self.grid.start_pos
        self.sim.load_route(result)
        self._last_robot_cell = self.robot.position

    def run_selected_algorithm(self) -> None:
        """Execute only the selected AI search algorithm using current warehouse positions."""
        _, _, algo_fn = ALGORITHM_OPTIONS[self.selected_index]
        result = run_two_stage_search(algo_fn, self.grid)
        self._apply_result(result)
        self.active_view = "warehouse"

    def start_simulation(self) -> None:
        """Start AGV-01 animation along the computed route."""
        self.selection_mode = None
        self.selection_notice = None
        if self.sim.start():
            self._counted_current_delivery = False
            self._last_robot_cell = self.robot.position
            self.active_view = "warehouse"

    def _refresh_comparison_chart_surface(self) -> None:
        """Regenerate Matplotlib chart surface when window resizes."""
        if self.comparison_report is None:
            return
        from evaluation.comparison import build_comparison_charts

        chart_w = max(480, self.main_panel_rect.width - 38)
        chart_h = max(180, self.main_panel_rect.height - 364)
        surf, _ = build_comparison_charts(
            self.comparison_report.results,
            output_path=None,
            size_px=(chart_w, chart_h),
            render_surface=True,
        )
        self.comparison_report.chart_surface = surf

    def run_compare_all(self) -> None:
        """Run BFS, DFS, UCS, and A* using identical current warehouse positions."""
        self.selection_mode = None
        self.selection_notice = None
        chart_w = max(480, self.main_panel_rect.width - 38)
        chart_h = max(180, self.main_panel_rect.height - 364)
        self.comparison_report = compare_all_algorithms(
            self.grid,
            two_stage=True,
            save_charts=True,
            chart_output_path="results/comparison_charts.png",
            chart_size=(chart_w, chart_h),
            render_chart_surface=True,
        )
        self._apply_result(self.comparison_report.results[self.selected_index])
        self.active_view = "comparison"

    def reset_all(self) -> None:
        """Reset simulation, robot to current Start position, and clear calculated routes."""
        self.robot.start_pos = self.grid.start_pos
        self.sim.reset()
        self.current_result = None
        self.comparison_report = None
        self.dropdown_open = False
        self.settings_open = False
        self.selection_mode = None
        self.selection_notice = None
        self._counted_current_delivery = False
        self._last_robot_cell = self.robot.position
        self.battery_percent = 98.0
        self.active_view = "warehouse"

    def update(self, dt: float) -> None:
        """Advance time-based AGV movement and update fleet counters."""
        self.sim.update(dt)

        if self.robot.position != self._last_robot_cell:
            self._last_robot_cell = self.robot.position
            self.battery_percent = max(15.0, self.battery_percent - 0.08)

        if self.sim.state == "DELIVERED" and not self._counted_current_delivery:
            self.completed_deliveries += 1
            self._counted_current_delivery = True

    def draw(self) -> None:
        """Render the complete fleet dashboard."""
        self.screen.fill(BG_MAIN)
        self._draw_top_navbar()
        self._draw_sidebar()
        self._draw_main_area()

        mouse_pos = pygame.mouse.get_pos()
        if self.dropdown_open:
            self._draw_dropdown_menu(mouse_pos)
        if self.settings_open:
            self._draw_settings_popover(mouse_pos)

        pygame.display.flip()

    def _draw_card(self, rect: pygame.Rect) -> None:
        """Draw a polished white card with 10px corners, subtle shadow, and 1px border."""
        pygame.draw.rect(self.screen, SHADOW_COLOR, rect.move(0, 2), border_radius=10)
        pygame.draw.rect(self.screen, PANEL_BG, rect, border_radius=10)
        pygame.draw.rect(self.screen, BORDER_COLOR, rect, width=1, border_radius=10)

    def _get_header_status(self) -> tuple[str, tuple[int, int, int], tuple[int, int, int], tuple[int, int, int]]:
        """Map simulation state to header pill labels: Ready, Running, Paused, Completed."""
        if self.sim.state == "DELIVERED":
            return "Completed", SUCCESS_GREEN_SOFT, SUCCESS_GREEN_BORDER, SUCCESS_GREEN
        if self.sim.state == "PAUSED":
            return "Paused", WARNING_AMBER_SOFT, WARNING_AMBER_BORDER, (165, 112, 32)
        if self.sim.state in ("MOVING_TO_PICKUP", "PICKING_UP", "MOVING_TO_DISPATCH"):
            return "Running", PRIMARY_BLUE_SOFT, PRIMARY_BLUE_BORDER, PRIMARY_BLUE
        return "Ready", BUTTON_BG, BORDER_COLOR, DARK_TEXT

    def _draw_top_navbar(self) -> None:
        """Draw the clean top navigation header."""
        pygame.draw.rect(self.screen, SHADOW_COLOR, (0, self.header_rect.bottom, self.width, 2))
        pygame.draw.rect(self.screen, PANEL_BG, self.header_rect)
        pygame.draw.line(
            self.screen, BORDER_COLOR,
            (0, self.header_rect.bottom - 1), (self.width, self.header_rect.bottom - 1), 1,
        )

        # Minimal geometric GridBot logo mark
        logo_rect = pygame.Rect(16, 13, 30, 30)
        pygame.draw.rect(self.screen, PRIMARY_BLUE, logo_rect, border_radius=8)
        pygame.draw.rect(self.screen, PANEL_BG, (22, 19, 7, 7), width=1, border_radius=1)
        pygame.draw.rect(self.screen, PANEL_BG, (33, 19, 7, 7), width=1, border_radius=1)
        pygame.draw.rect(self.screen, PANEL_BG, (22, 30, 18, 6), border_radius=2)

        brand_surf = self.font_brand.render("GridBot", True, DARK_TEXT)
        self.screen.blit(brand_surf, (56, 16))

        div_x = 56 + brand_surf.get_width() + 14
        pygame.draw.line(self.screen, BORDER_COLOR, (div_x, 16), (div_x, 40), 1)

        wh_surf = self.font_label.render("Main Warehouse", True, SECONDARY_TEXT)
        self.screen.blit(wh_surf, (div_x + 14, 20))

        # Status & fleet telemetry pills on the right
        status_text, st_bg, st_border, st_fg = self._get_header_status()
        chips = [
            (f"Completed Deliveries: {self.completed_deliveries}", SUCCESS_GREEN_SOFT, SUCCESS_GREEN_BORDER, SUCCESS_GREEN, SUCCESS_GREEN),
            ("Active Robots: 1", BUTTON_BG, BORDER_COLOR, DARK_TEXT, PRIMARY_BLUE),
            (f"Status: {status_text}", st_bg, st_border, st_fg, st_fg),
        ]

        rx = self.settings_btn.x - 10
        for text, bg, border, fg, dot_color in chips:
            txt_surf = self.font_small_med.render(text, True, fg)
            chip_w = txt_surf.get_width() + 30
            chip_rect = pygame.Rect(rx - chip_w, 14, chip_w, 28)
            pygame.draw.rect(self.screen, bg, chip_rect, border_radius=14)
            pygame.draw.rect(self.screen, border, chip_rect, width=1, border_radius=14)
            pygame.draw.circle(self.screen, dot_color, (chip_rect.x + 12, chip_rect.centery), 3)
            self.screen.blit(txt_surf, (chip_rect.x + 20, chip_rect.y + 7))
            rx = chip_rect.x - 8

        # Settings gear button
        hovered = self.settings_btn.collidepoint(pygame.mouse.get_pos())
        s_bg = BUTTON_HOVER if (hovered or self.settings_open) else BUTTON_BG
        s_border = PRIMARY_BLUE if (hovered or self.settings_open) else BORDER_COLOR
        pygame.draw.rect(self.screen, s_bg, self.settings_btn, border_radius=8)
        pygame.draw.rect(self.screen, s_border, self.settings_btn, width=1, border_radius=8)
        gx, gy = self.settings_btn.center
        pygame.draw.circle(self.screen, DARK_TEXT, (gx, gy), 5, width=2)
        for angle in range(0, 360, 45):
            rad = math.radians(angle)
            px = gx + int(round(math.cos(rad) * 7))
            py = gy + int(round(math.sin(rad) * 7))
            pygame.draw.circle(self.screen, DARK_TEXT, (px, py), 1)

    def _draw_sidebar(self) -> None:
        """Draw the four refined sidebar cards with Inter typography and position controls."""
        mouse_pos = pygame.mouse.get_pos()
        compact = self.height < 790

        # 1. WAREHOUSE OPERATIONS
        self._draw_card(self.ops_card_rect)
        ox = self.ops_card_rect.x + 14
        oy = self.ops_card_rect.y + 9
        self.screen.blit(self.font_heading.render("Warehouse Operations", True, DARK_TEXT), (ox, oy))

        completed = self.completed_deliveries
        pending = 0 if self.sim.state == "DELIVERED" else 1
        total_missions = completed + pending
        kpi_w = (self.ops_card_rect.width - 28 - 16) // 3
        kpi_h = self.ops_card_rect.height - 34
        kpis = [
            ("Total", str(total_missions), PRIMARY_BLUE, PRIMARY_BLUE_SOFT),
            ("Pending", str(pending), WARNING_AMBER, WARNING_AMBER_SOFT),
            ("Completed", str(completed), SUCCESS_GREEN, SUCCESS_GREEN_SOFT),
        ]
        for idx, (label, val, color, tint) in enumerate(kpis):
            box = pygame.Rect(ox + idx * (kpi_w + 8), oy + 22, kpi_w, kpi_h)
            pygame.draw.rect(self.screen, FLOOR_BG, box, border_radius=8)
            pygame.draw.rect(self.screen, BORDER_COLOR, box, width=1, border_radius=8)
            accent_bar = pygame.Rect(box.x + 1, box.y + 6, 3, box.height - 12)
            pygame.draw.rect(self.screen, color, accent_bar, border_radius=2)
            v_surf = self.font_kpi.render(val, True, DARK_TEXT)
            l_surf = self.font_small_med.render(label, True, SECONDARY_TEXT)
            self.screen.blit(v_surf, (box.x + 10, box.y + (2 if compact else 4)))
            self.screen.blit(l_surf, (box.x + 10, box.bottom - 17))

        # 2. ROBOT FLEET (AGV-01)
        self._draw_card(self.fleet_card_rect)
        fx = self.fleet_card_rect.x + 14
        f_right = self.fleet_card_rect.right - 14
        fy = self.fleet_card_rect.y + 10
        self.screen.blit(self.font_heading.render("Robot Fleet", True, DARK_TEXT), (fx, fy))

        snap = self.sim.get_snapshot()
        id_pill = pygame.Rect(fx, fy + 22, 66, 22)
        pygame.draw.rect(self.screen, PRIMARY_BLUE, id_pill, border_radius=6)
        id_surf = self.font_button.render(self.robot.robot_id, True, PANEL_BG)
        self.screen.blit(id_surf, id_surf.get_rect(center=id_pill.center))

        # Clear Idle / Running / Paused / Delivered status indicator pill
        if self.sim.state == "PAUSED":
            st_lbl, st_bg, st_bd, st_fg = "Paused", WARNING_AMBER_SOFT, WARNING_AMBER_BORDER, (165, 112, 32)
        elif self.sim.state in ("MOVING_TO_PICKUP", "PICKING_UP", "MOVING_TO_DISPATCH"):
            st_lbl, st_bg, st_bd, st_fg = "Running", PRIMARY_BLUE_SOFT, PRIMARY_BLUE_BORDER, PRIMARY_BLUE
        elif self.sim.state == "DELIVERED":
            st_lbl, st_bg, st_bd, st_fg = "Delivered", SUCCESS_GREEN_SOFT, SUCCESS_GREEN_BORDER, SUCCESS_GREEN
        else:
            st_lbl, st_bg, st_bd, st_fg = "Idle", BUTTON_BG, BORDER_COLOR, SECONDARY_TEXT

        st_surf = self.font_small_med.render(st_lbl, True, st_fg)
        st_pill_w = st_surf.get_width() + 24
        st_pill = pygame.Rect(f_right - st_pill_w, fy + 22, st_pill_w, 22)
        pygame.draw.rect(self.screen, st_bg, st_pill, border_radius=11)
        pygame.draw.rect(self.screen, st_bd, st_pill, width=1, border_radius=11)
        pygame.draw.circle(self.screen, st_fg, (st_pill.x + 10, st_pill.centery), 3)
        self.screen.blit(st_surf, (st_pill.x + 17, st_pill.y + 4))

        task_map = {
            "IDLE": "Route Ready" if (self.current_result and self.current_result.found) else "Awaiting Route",
            "MOVING_TO_PICKUP": "Leg 1: To Pickup",
            "PICKING_UP": "Collecting Cargo",
            "MOVING_TO_DISPATCH": "Leg 2: To Dispatch",
            "PAUSED": "Paused Mid-Route",
            "DELIVERED": "Delivery Complete",
        }
        spd_rate = SPEED_SETTINGS[self.sim.speed_mode]["cells_per_sec"]
        battery_int = int(round(self.battery_percent))

        fleet_rows = [
            ("Task", task_map.get(self.sim.state, "Idle"), DARK_TEXT),
            ("Battery", f"{battery_int}%", SUCCESS_GREEN),
            ("Location", f"{self.robot.position}", DARK_TEXT),
            ("Destination", snap.current_destination, DARK_TEXT),
            ("Speed", f"{self.sim.speed_mode} ({spd_rate:.0f} c/s)", DARK_TEXT),
            ("Package", snap.package_status, SUCCESS_GREEN if snap.package_status != "Waiting at Pickup" else SECONDARY_TEXT),
        ]

        row_step = 19 if compact else 23
        ry = fy + (47 if compact else 49)
        for label, value, color in fleet_rows:
            self.screen.blit(self.font_label.render(label, True, SECONDARY_TEXT), (fx, ry))
            if label == "Battery":
                bar_rect = pygame.Rect(f_right - 88, ry + 5, 48, 7)
                pygame.draw.rect(self.screen, DIVIDER_COLOR, bar_rect, border_radius=4)
                fill_w = max(4, int(bar_rect.width * (self.battery_percent / 100.0)))
                pygame.draw.rect(self.screen, SUCCESS_GREEN, (bar_rect.x, bar_rect.y, fill_w, bar_rect.height), border_radius=4)
            val_surf = self.font_value.render(value, True, color)
            self.screen.blit(val_surf, val_surf.get_rect(topright=(f_right, ry)))
            ry += row_step
            pygame.draw.line(self.screen, DIVIDER_COLOR, (fx, ry - 3), (f_right, ry - 3), 1)

        # 3. MISSION CONTROLS
        self._draw_card(self.controls_card_rect)
        mx = self.controls_card_rect.x + 14
        my = self.controls_card_rect.y + 9
        self.screen.blit(self.font_heading.render("Mission Controls", True, DARK_TEXT), (mx, my))

        can_start = self.sim.can_start() and self.sim.state in ("IDLE", "DELIVERED")
        can_pause = self.sim.state in ("MOVING_TO_PICKUP", "PICKING_UP", "MOVING_TO_DISPATCH")
        can_resume = self.sim.state == "PAUSED"

        self._draw_button(self.start_btn, "Start Simulation", mouse_pos, style="green", enabled=can_start)
        self._draw_button(self.pause_btn, "Pause", mouse_pos, enabled=can_pause)
        self._draw_button(self.resume_btn, "Resume", mouse_pos, style="primary", enabled=can_resume)
        self._draw_button(self.reset_btn, "Reset", mouse_pos)

        self.screen.blit(
            self.font_label.render("Speed:", True, SECONDARY_TEXT),
            (mx, self.speed_normal_btn.y + 4),
        )
        self._draw_toggle_pill(self.speed_normal_btn, "Normal", self.sim.speed_mode == "Normal")
        self._draw_toggle_pill(self.speed_fast_btn, "Fast", self.sim.speed_mode == "Fast")

        # 4. PATHFINDING CONFIGURATION & DYNAMIC POSITION SELECTION
        self._draw_card(self.pathfinding_card_rect)
        px = self.pathfinding_card_rect.x + 14
        p_right = self.pathfinding_card_rect.right - 14
        py = self.pathfinding_card_rect.y + 9
        self.screen.blit(
            self.font_heading.render("Pathfinding & Positions", True, DARK_TEXT),
            (px, py),
        )

        if self.selection_mode is not None:
            self._draw_button(self.cancel_selection_btn, "Cancel Selection", mouse_pos, style="amber")

        self._draw_position_selector_btn(
            self.set_start_btn,
            "Set Robot Start Position",
            self.grid.start_pos,
            PRIMARY_BLUE,
            PRIMARY_BLUE_SOFT,
            active=(self.selection_mode == "start"),
            mouse_pos=mouse_pos,
        )
        self._draw_position_selector_btn(
            self.set_pickup_btn,
            "Set Package Pickup Position",
            self.grid.pickup_pos,
            SUCCESS_GREEN,
            SUCCESS_GREEN_SOFT,
            active=(self.selection_mode == "pickup"),
            mouse_pos=mouse_pos,
        )
        self._draw_position_selector_btn(
            self.set_dispatch_btn,
            "Set Dispatch Position",
            self.grid.dispatch_pos,
            WARNING_AMBER,
            WARNING_AMBER_SOFT,
            active=(self.selection_mode == "dispatch"),
            mouse_pos=mouse_pos,
        )

        div_y = self.set_dispatch_btn.bottom + (5 if compact else 7)
        pygame.draw.line(self.screen, DIVIDER_COLOR, (px, div_y), (p_right, div_y), 1)

        # Prominent algorithm dropdown
        dd_hovered = self.dropdown_rect.collidepoint(mouse_pos)
        dd_border = PRIMARY_BLUE if (self.dropdown_open or dd_hovered) else BORDER_COLOR
        pygame.draw.rect(self.screen, FLOOR_BG, self.dropdown_rect, border_radius=8)
        pygame.draw.rect(self.screen, dd_border, self.dropdown_rect, width=1, border_radius=8)

        _, selected_label, _ = ALGORITHM_OPTIONS[self.selected_index]
        lbl_surf = self.font_value.render(selected_label, True, DARK_TEXT)
        self.screen.blit(
            lbl_surf,
            (self.dropdown_rect.x + 10, self.dropdown_rect.y + (self.dropdown_rect.height - lbl_surf.get_height()) // 2),
        )
        cx = self.dropdown_rect.right - 14
        cy = self.dropdown_rect.centery
        chev = (
            [(cx - 4, cy + 2), (cx + 4, cy + 2), (cx, cy - 3)]
            if self.dropdown_open
            else [(cx - 4, cy - 2), (cx + 4, cy - 2), (cx, cy + 3)]
        )
        pygame.draw.polygon(self.screen, SECONDARY_TEXT, chev)

        self._draw_button(self.run_btn, "Run Selected Algorithm", mouse_pos, style="primary")
        self._draw_button(self.compare_btn, "Compare All Algorithms", mouse_pos, style="outline")

    def _draw_position_selector_btn(
        self,
        rect: pygame.Rect,
        label: str,
        coords: tuple[int, int],
        accent: tuple[int, int, int],
        soft_bg: tuple[int, int, int],
        active: bool,
        mouse_pos: tuple[int, int],
    ) -> None:
        """Draw a compact dynamic position selector button with live coordinate badge."""
        hovered = rect.collidepoint(mouse_pos)
        bg = soft_bg if active else (BUTTON_HOVER if hovered else BUTTON_BG)
        border = accent if active else (PRIMARY_BLUE if hovered else BORDER_COLOR)
        width = 2 if active else 1

        pygame.draw.rect(self.screen, bg, rect, border_radius=8)
        pygame.draw.rect(self.screen, border, rect, width=width, border_radius=8)

        pygame.draw.circle(self.screen, accent, (rect.x + 12, rect.centery), 4)
        text = f"{label}" if not active else f"Click Map: {label.replace('Set ', '')}"
        lbl_surf = self.font_small_med.render(text, True, DARK_TEXT)
        self.screen.blit(lbl_surf, (rect.x + 22, rect.y + (rect.height - lbl_surf.get_height()) // 2))

        coord_surf = self.font_small_med.render(str(coords), True, accent if active else SECONDARY_TEXT)
        self.screen.blit(coord_surf, coord_surf.get_rect(midright=(rect.right - 10, rect.centery)))

    def _draw_main_area(self) -> None:
        """Draw the right-hand warehouse floor plan or comparison dashboard."""
        self._draw_card(self.main_panel_rect)
        mx = self.main_panel_rect.x
        my = self.main_panel_rect.y
        mw = self.main_panel_rect.width
        mouse_pos = pygame.mouse.get_pos()

        title_text = (
            "Main Warehouse"
            if self.active_view == "warehouse"
            else "Algorithm Comparison & Performance"
        )
        title_surf = self.font_panel_title.render(title_text, True, DARK_TEXT)
        self.screen.blit(title_surf, (mx + 16, my + 13))

        badge_x = mx + 16 + title_surf.get_width() + 10
        badge_rect = pygame.Rect(badge_x, my + 13, 58, 20)
        pygame.draw.rect(self.screen, PRIMARY_BLUE_SOFT, badge_rect, border_radius=10)
        pygame.draw.rect(self.screen, PRIMARY_BLUE_BORDER, badge_rect, width=1, border_radius=10)
        b_txt = self.font_small_med.render("2D View", True, PRIMARY_BLUE)
        self.screen.blit(b_txt, b_txt.get_rect(center=badge_rect.center))

        self._draw_toggle_pill(self.warehouse_tab_btn, "Floor Plan", self.active_view == "warehouse")
        self._draw_toggle_pill(self.comparison_tab_btn, "Comparison & Charts", self.active_view == "comparison")

        map_tools_enabled = self.active_view == "warehouse"
        self._draw_button(self.zoom_out_btn, "-", mouse_pos, enabled=map_tools_enabled)
        zoom_pct = f"{int(round(self.warehouse.zoom_level * 100))}%"
        zoom_surf = self.font_small_med.render(zoom_pct, True, SECONDARY_TEXT)
        zoom_cx = (self.zoom_out_btn.right + self.zoom_in_btn.left) // 2
        self.screen.blit(zoom_surf, zoom_surf.get_rect(center=(zoom_cx, self.zoom_out_btn.centery)))
        self._draw_button(self.zoom_in_btn, "+", mouse_pos, enabled=map_tools_enabled)
        self._draw_toggle_pill(
            self.grid_toggle_btn,
            "Grid",
            self.warehouse.show_grid_lines and map_tools_enabled,
        )
        self._draw_button(self.reset_view_btn, "Reset View", mouse_pos, enabled=map_tools_enabled)

        pygame.draw.line(self.screen, BORDER_COLOR, (mx + 14, my + 46), (mx + mw - 14, my + 46), 1)

        if self.active_view == "warehouse":
            self._draw_warehouse_view(mouse_pos)
        else:
            self._draw_comparison_view()

    def _draw_warehouse_view(self, mouse_pos: tuple[int, int]) -> None:
        """Render status strip, facility floor plan, AGV-01, bottom metrics card, and legend."""
        self.sim_vis.draw_status_banner(
            self.screen,
            self.status_banner_rect,
            self.sim,
            override_notice=self.selection_notice,
        )

        explored = self.current_result.explored_nodes if self.current_result else None
        path = self.current_result.path if self.current_result else None
        stage_paths = self.current_result.stage_paths if self.current_result else None
        package_at_pickup = self.sim.package_status == "Waiting at Pickup"
        hover_cell = (
            self.warehouse.pixel_to_grid(mouse_pos)
            if self.selection_mode is not None
            else None
        )

        self.warehouse.draw(
            self.screen,
            explored_cells=explored,
            path=path,
            stage_paths=stage_paths,
            package_at_pickup=package_at_pickup,
            selection_mode=self.selection_mode,
            hover_cell=hover_cell,
        )
        prev_clip = self.screen.get_clip()
        self.screen.set_clip(self.warehouse.area_rect)
        try:
            self.sim_vis.draw_station_package_badges(self.screen, self.warehouse, self.sim)
            self.robot.draw(
                self.screen,
                self.warehouse.origin_x,
                self.warehouse.origin_y,
                self.warehouse.cell_size,
            )
        finally:
            self.screen.set_clip(prev_clip)

        # Refined bottom metrics panel (Section 5)
        pygame.draw.rect(self.screen, FLOOR_BG, self.telemetry_bar_rect, border_radius=8)
        pygame.draw.rect(self.screen, BORDER_COLOR, self.telemetry_bar_rect, width=1, border_radius=8)

        snap = self.sim.get_snapshot()
        selected_short = ALGORITHM_OPTIONS[self.selected_index][0]
        if self.current_result is not None:
            res = self.current_result
            metrics = [
                ("Algorithm", res.algorithm, PRIMARY_BLUE),
                ("Path Length", f"{res.path_length} moves" if res.found else "N/A", DARK_TEXT),
                ("Total Cost", format_cost(res.total_cost), DARK_TEXT),
                ("Nodes Explored", str(res.nodes_explored), DARK_TEXT),
                ("Execution Time", format_execution_time(res.execution_time), DARK_TEXT),
                (
                    "Delivery Status",
                    snap.package_status if res.found else "Unreachable",
                    SUCCESS_GREEN if snap.package_status == "Delivered" else (ERROR_RED if not res.found else PRIMARY_BLUE),
                ),
            ]
        else:
            metrics = [
                ("Algorithm", selected_short, PRIMARY_BLUE),
                ("Path Length", "—", SECONDARY_TEXT),
                ("Total Cost", "—", SECONDARY_TEXT),
                ("Nodes Explored", "—", SECONDARY_TEXT),
                ("Execution Time", "—", SECONDARY_TEXT),
                ("Delivery Status", "Not Started", SECONDARY_TEXT),
            ]

        col_w = self.telemetry_bar_rect.width // len(metrics)
        val_font = self.font_value if self.width < 1200 else self.font_metric_val
        for idx, (label, val, color) in enumerate(metrics):
            bx = self.telemetry_bar_rect.x + idx * col_w
            if idx > 0:
                pygame.draw.line(
                    self.screen, BORDER_COLOR,
                    (bx, self.telemetry_bar_rect.y + 9),
                    (bx, self.telemetry_bar_rect.bottom - 9), 1,
                )
            lbl_surf = self.font_small_med.render(label, True, SECONDARY_TEXT)
            val_surf = val_font.render(val, True, color)
            self.screen.blit(lbl_surf, (bx + 10, self.telemetry_bar_rect.y + 8))
            self.screen.blit(val_surf, (bx + 10, self.telemetry_bar_rect.y + 26))

        # Compact map legend
        legend_items = [
            ("Aisle", FLOOR_BG, BORDER_COLOR),
            ("Rack", RACK_GREY, (108, 121, 125)),
            ("Obstacle", WARNING_AMBER, SECONDARY_TEXT),
            ("Start", PRIMARY_BLUE_SOFT, PRIMARY_BLUE),
            ("Pickup", SUCCESS_GREEN_SOFT, SUCCESS_GREEN),
            ("Dispatch", WARNING_AMBER_SOFT, WARNING_AMBER),
            ("Explored", (231, 235, 234), (185, 192, 190)),
            ("Leg 1", PRIMARY_BLUE, PRIMARY_BLUE),
            ("Leg 2", SUCCESS_GREEN, SUCCESS_GREEN),
            ("AGV-01", PRIMARY_BLUE, PRIMARY_BLUE_DARK),
        ]
        lx = self.legend_bar_rect.x
        ly = self.legend_bar_rect.y + 4
        for name, fill, border in legend_items:
            txt = self.font_small_med.render(name, True, SECONDARY_TEXT)
            item_w = 15 + txt.get_width() + 10
            if lx + item_w > self.legend_bar_rect.right:
                break
            swatch = pygame.Rect(lx, ly + 2, 11, 11)
            pygame.draw.rect(self.screen, fill, swatch, border_radius=3)
            pygame.draw.rect(self.screen, border, swatch, width=1, border_radius=3)
            self.screen.blit(txt, (lx + 15, ly))
            lx += item_w

    def _draw_comparison_view(self) -> None:
        """Render algorithm comparison table, best-algorithm analysis, and 2x2 Inter charts."""
        self.comparison_row_rects = []
        x = self.main_panel_rect.x + 18
        w = self.main_panel_rect.width - 36

        if self.comparison_report is None:
            empty_box = pygame.Rect(x, self.main_panel_rect.y + 84, w, 160)
            pygame.draw.rect(self.screen, FLOOR_BG, empty_box, border_radius=10)
            pygame.draw.rect(self.screen, BORDER_COLOR, empty_box, width=1, border_radius=10)
            msg1 = self.font_panel_title.render("No Comparison Results Yet", True, DARK_TEXT)
            msg2 = self.font_desc.render(
                "Click Compare All Algorithms in the left sidebar to evaluate BFS, DFS, UCS, and A*.",
                True, SECONDARY_TEXT,
            )
            self.screen.blit(msg1, msg1.get_rect(center=(empty_box.centerx, empty_box.centery - 12)))
            self.screen.blit(msg2, msg2.get_rect(center=(empty_box.centerx, empty_box.centery + 14)))
            return

        y = self.main_panel_rect.y + 56
        self.screen.blit(
            self.font_heading.render(
                "Algorithm Comparison Table  (Click a row to inspect route on Floor Plan)",
                True, DARK_TEXT,
            ),
            (x, y),
        )
        y += 22

        col_specs = [
            ("Algorithm", "Algorithm", 105),
            ("Path Length", "Path Length", 115),
            ("Total Cost", "Movement Cost", 125),
            ("Nodes Explored", "Nodes Explored", 135),
            ("Execution Time", "Execution Time", 145),
            ("Status", "Status", w - 625),
        ]

        header_rect = pygame.Rect(x, y, w, 28)
        pygame.draw.rect(self.screen, FLOOR_BG, header_rect, border_radius=6)
        pygame.draw.rect(self.screen, BORDER_COLOR, header_rect, width=1, border_radius=6)

        cx = x + 12
        for _, header_label, col_w in col_specs:
            self.screen.blit(self.font_small_med.render(header_label, True, SECONDARY_TEXT), (cx, y + 7))
            cx += col_w
        y += 30

        winner_name = self.comparison_report.analysis.recommended_algorithm
        mouse_pos = pygame.mouse.get_pos()

        for idx, row_data in enumerate(self.comparison_report.table_rows):
            row_rect = pygame.Rect(x, y, w, 26)
            self.comparison_row_rects.append((row_rect, idx))

            is_winner = row_data["Algorithm"] == winner_name
            hovered = row_rect.collidepoint(mouse_pos)
            row_bg = SUCCESS_GREEN_SOFT if is_winner else (BUTTON_HOVER if hovered else PANEL_BG)
            pygame.draw.rect(self.screen, row_bg, row_rect)
            pygame.draw.line(self.screen, DIVIDER_COLOR, (x, row_rect.bottom), (x + w, row_rect.bottom), 1)

            cx = x + 12
            for data_key, _, col_w in col_specs:
                val = row_data[data_key]
                color = DARK_TEXT
                if data_key == "Status":
                    color = SUCCESS_GREEN if val == "Path Found" else ERROR_RED
                elif data_key == "Algorithm" and is_winner:
                    color = SUCCESS_GREEN
                font = self.font_value if data_key in ("Algorithm", "Status") else self.font_desc
                self.screen.blit(font.render(val, True, color), (cx, y + 5))
                cx += col_w
            y += 26

        # BEST ALGORITHM ANALYSIS card
        y += 10
        self.screen.blit(
            self.font_heading.render("Best Algorithm Analysis", True, DARK_TEXT),
            (x, y),
        )
        y += 20

        analysis = self.comparison_report.analysis
        analysis_box = pygame.Rect(x, y, w, 98)
        box_bg = SUCCESS_GREEN_SOFT if analysis.recommended_algorithm else ERROR_SOFT
        box_border = SUCCESS_GREEN_BORDER if analysis.recommended_algorithm else ERROR_BORDER
        head_color = SUCCESS_GREEN if analysis.recommended_algorithm else ERROR_RED

        pygame.draw.rect(self.screen, box_bg, analysis_box, border_radius=8)
        pygame.draw.rect(self.screen, box_border, analysis_box, width=1, border_radius=8)

        ay = analysis_box.y + 8
        self.screen.blit(self.font_panel_title.render(analysis.headline, True, head_color), (x + 12, ay))
        ay += 22
        for line in self._wrap_text(self.font_desc, analysis.explanation, w - 24):
            self.screen.blit(self.font_desc.render(line, True, DARK_TEXT), (x + 12, ay))
            ay += 16
        ay += 2
        for line in self._wrap_text(self.font_small, analysis.tradeoffs, w - 24):
            self.screen.blit(self.font_small.render(line, True, SECONDARY_TEXT), (x + 12, ay))
            ay += 15

        chart_y = analysis_box.bottom + 10
        if self.comparison_report.chart_surface is not None:
            chart_h = self.main_panel_rect.bottom - chart_y - 12
            chart_frame = pygame.Rect(x, chart_y, w, max(180, chart_h))
            pygame.draw.rect(self.screen, PANEL_BG, chart_frame, border_radius=8)
            prev_clip = self.screen.get_clip()
            self.screen.set_clip(chart_frame.inflate(-2, -2))
            self.screen.blit(self.comparison_report.chart_surface, (x + 1, chart_y + 1))
            self.screen.set_clip(prev_clip)
            pygame.draw.rect(self.screen, BORDER_COLOR, chart_frame, width=1, border_radius=8)

    def _draw_dropdown_menu(self, mouse_pos: tuple[int, int]) -> None:
        """Render floating algorithm selection menu."""
        option_rects = self._get_dropdown_option_rects()
        top_y = min(r.y for r in option_rects)
        menu_rect = pygame.Rect(
            self.dropdown_rect.x, top_y, self.dropdown_rect.width, len(option_rects) * 28
        )
        pygame.draw.rect(self.screen, SHADOW_COLOR, menu_rect.move(0, 2), border_radius=8)
        pygame.draw.rect(self.screen, PANEL_BG, menu_rect, border_radius=8)

        for idx, (opt_rect, (_, label, _)) in enumerate(zip(option_rects, ALGORITHM_OPTIONS)):
            is_selected = idx == self.selected_index
            is_hovered = opt_rect.collidepoint(mouse_pos)
            if is_selected or is_hovered:
                pygame.draw.rect(self.screen, PRIMARY_BLUE_SOFT, opt_rect, border_radius=6)
            color = PRIMARY_BLUE if is_selected else DARK_TEXT
            font = self.font_value if is_selected else self.font_label
            self.screen.blit(font.render(label, True, color), (opt_rect.x + 10, opt_rect.y + 6))

        pygame.draw.rect(self.screen, PRIMARY_BLUE, menu_rect, width=1, border_radius=8)

    def _draw_settings_popover(self, mouse_pos: tuple[int, int]) -> None:
        """Render lightweight configuration popover from top-right settings icon."""
        pop = self.settings_popover_rect
        pygame.draw.rect(self.screen, SHADOW_COLOR, pop.move(0, 2), border_radius=10)
        pygame.draw.rect(self.screen, PANEL_BG, pop, border_radius=10)
        pygame.draw.rect(self.screen, BORDER_COLOR, pop, width=1, border_radius=10)

        self.screen.blit(
            self.font_heading.render("Warehouse Settings", True, DARK_TEXT),
            (pop.x + 14, pop.y + 12),
        )
        self.screen.blit(
            self.font_small.render(f"Facility: Main Warehouse ({self.grid.rows} × {self.grid.cols})", True, SECONDARY_TEXT),
            (pop.x + 14, pop.y + 32),
        )
        grid_lbl = f"Floor Grid: {'Visible' if self.warehouse.show_grid_lines else 'Hidden'}  [G]"
        spd_lbl = f"AGV Speed: {self.sim.speed_mode}"
        self._draw_button(self.popover_grid_btn, grid_lbl, mouse_pos)
        self._draw_button(self.popover_speed_btn, spd_lbl, mouse_pos)
        self._draw_button(self.popover_restore_btn, "Restore Default Positions", mouse_pos)
        self.screen.blit(
            self.font_small.render("Space: Pause/Resume  •  R: Reset  •  Esc: Cancel", True, SECONDARY_TEXT),
            (pop.x + 14, pop.bottom - 20),
        )

    def _draw_toggle_pill(self, rect: pygame.Rect, label: str, active: bool) -> None:
        """Draw a compact segmented toggle pill."""
        bg = PRIMARY_BLUE_SOFT if active else BUTTON_BG
        border = PRIMARY_BLUE if active else BORDER_COLOR
        fg = PRIMARY_BLUE if active else SECONDARY_TEXT
        pygame.draw.rect(self.screen, bg, rect, border_radius=8)
        pygame.draw.rect(self.screen, border, rect, width=1, border_radius=8)
        txt = self.font_small_med.render(label, True, fg)
        self.screen.blit(txt, txt.get_rect(center=rect.center))

    def _draw_button(
        self,
        rect: pygame.Rect,
        text: str,
        mouse_pos: tuple[int, int],
        style: str = "default",
        enabled: bool = True,
    ) -> None:
        """Draw a polished button with clear enabled/disabled states."""
        hovered = enabled and rect.collidepoint(mouse_pos)
        if not enabled:
            bg, border, text_color = BUTTON_DISABLED, BORDER_COLOR, TEXT_DISABLED
        elif style == "primary":
            bg = PRIMARY_BLUE_DARK if hovered else PRIMARY_BLUE
            border, text_color = PRIMARY_BLUE_DARK, PANEL_BG
        elif style == "green":
            bg = SUCCESS_GREEN_DARK if hovered else SUCCESS_GREEN
            border, text_color = SUCCESS_GREEN_DARK, PANEL_BG
        elif style == "amber":
            bg = WARNING_AMBER_SOFT if hovered else PANEL_BG
            border, text_color = WARNING_AMBER, (165, 112, 32)
        elif style == "outline":
            bg = PRIMARY_BLUE_SOFT if hovered else PANEL_BG
            border, text_color = PRIMARY_BLUE, PRIMARY_BLUE
        else:
            bg = BUTTON_HOVER if hovered else BUTTON_BG
            border = PRIMARY_BLUE if hovered else BORDER_COLOR
            text_color = PRIMARY_BLUE if hovered else DARK_TEXT

        pygame.draw.rect(self.screen, bg, rect, border_radius=8)
        pygame.draw.rect(self.screen, border, rect, width=1, border_radius=8)
        lbl = self.font_button.render(text, True, text_color)
        self.screen.blit(lbl, lbl.get_rect(center=rect.center))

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
        """Run the main Pygame event, simulation update, and render loop."""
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
