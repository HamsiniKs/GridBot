"""
Industrial warehouse floor-plan renderer for GridBot.

Draws a clean top-down 2D warehouse floor plan with labeled storage rack rows
(R01–R08), aisle markers (A1–A5, B1–B3), loading/charging/pickup/dispatch bays,
obstacles, explored-cell shading, planned AGV routes, and zoom/resize support.
"""

import pygame

from environment.fonts import get_font
from environment.grid import WarehouseGrid


class WarehouseRenderer:
    """Renders the 2D warehouse facility floor plan from a WarehouseGrid."""

    MIN_ZOOM = 0.75
    MAX_ZOOM = 1.50
    ZOOM_STEP = 0.15

    def __init__(self, grid: WarehouseGrid, area_rect: pygame.Rect) -> None:
        self.grid = grid
        self.area_rect = area_rect
        self.show_grid_lines = True
        self.zoom_level = 1.0

        self.cell_size = 34
        self.grid_width = 0
        self.grid_height = 0
        self.origin_x = 0
        self.origin_y = 0
        self._recompute_geometry()

        # Refined industrial palette (Section 6)
        self.colors = {
            "floor": (250, 251, 250),           # Clean off-white floor
            "floor_border": (198, 206, 203),    # Crisp facility boundary
            "grid_line": (232, 236, 235),       # Subtle floor grid lines
            "lane_dash": (216, 222, 220),       # Subtle aisle lane guide
            "coord_text": (104, 119, 128),      # #687780 Secondary text
            "rack_fill": (137, 150, 154),       # #89969A Rack grey
            "rack_border": (108, 121, 125),     # Crisp rack outline
            "rack_shelf": (162, 173, 177),      # Internal bay divider
            "rack_label_bg": (255, 255, 255),   # Clean identifier pill
            "obstacle_fill": (228, 232, 230),   # Muted industrial obstacle
            "obstacle_border": (104, 119, 128), # Border
            "amber": (211, 154, 66),            # #D39A42 Warning / dispatch amber
            "blue": (40, 106, 145),             # #286A91 Primary blue
            "teal": (67, 134, 106),             # #43866A Success green / pickup
            "start_fill": (233, 241, 246),      # Soft blue charging dock
            "pickup_fill": (234, 243, 239),     # Soft green pickup zone
            "dispatch_fill": (249, 241, 228),   # Soft amber dispatch zone
            "explored_fill": (231, 235, 234),   # Muted grey explored cells
            "explored_border": (214, 220, 218),
            "path_leg1_fill": (233, 241, 246),  # Subtle blue path tint
            "path_leg2_fill": (234, 243, 239),  # Subtle green path tint
            "text_primary": (38, 52, 59),       # #26343B Dark text
            "invalid_red": (184, 62, 62),
        }

        self._coord_font = None
        self._zone_font = None
        self._label_font = None

    def _init_fonts(self) -> None:
        """Lazily initialize Inter fonts after pygame.init()."""
        if self._coord_font is None:
            self._coord_font = get_font("medium", 12)
        if self._zone_font is None:
            self._zone_font = get_font("semibold", 10)
        if self._label_font is None:
            self._label_font = get_font("semibold", 12)

    def update_area(self, area_rect: pygame.Rect) -> None:
        """Update available canvas rectangle on window resize and recompute layout."""
        self.area_rect = area_rect
        self._recompute_geometry()

    def _recompute_geometry(self) -> None:
        """Compute centered grid pixel dimensions from area_rect and zoom_level."""
        padding_x = 34
        padding_y = 28
        avail_w = max(200, self.area_rect.width - padding_x * 2)
        avail_h = max(160, self.area_rect.height - padding_y * 2)

        base_cell = max(18, min(avail_w // self.grid.cols, avail_h // self.grid.rows))
        self.cell_size = max(16, int(round(base_cell * self.zoom_level)))
        self.grid_width = self.cell_size * self.grid.cols
        self.grid_height = self.cell_size * self.grid.rows

        self.origin_x = self.area_rect.x + (self.area_rect.width - self.grid_width) // 2 + 6
        self.origin_y = self.area_rect.y + (self.area_rect.height - self.grid_height) // 2 + 6

    def zoom_in(self) -> float:
        """Increase floor-plan zoom level up to MAX_ZOOM."""
        self.zoom_level = min(self.MAX_ZOOM, round(self.zoom_level + self.ZOOM_STEP, 2))
        self._recompute_geometry()
        return self.zoom_level

    def zoom_out(self) -> float:
        """Decrease floor-plan zoom level down to MIN_ZOOM."""
        self.zoom_level = max(self.MIN_ZOOM, round(self.zoom_level - self.ZOOM_STEP, 2))
        self._recompute_geometry()
        return self.zoom_level

    def reset_view(self) -> None:
        """Restore default 100% zoom and centered floor-plan alignment."""
        self.zoom_level = 1.0
        self._recompute_geometry()

    def toggle_grid_lines(self) -> bool:
        """Toggle visibility of internal floor grid lines."""
        self.show_grid_lines = not self.show_grid_lines
        return self.show_grid_lines

    def grid_to_rect(self, row: int, col: int) -> pygame.Rect:
        """Convert (row, col) grid coordinates to a Pygame pixel rectangle."""
        x = self.origin_x + col * self.cell_size
        y = self.origin_y + row * self.cell_size
        return pygame.Rect(x, y, self.cell_size, self.cell_size)

    def pixel_to_grid(self, pixel_pos: tuple[int, int]) -> tuple[int, int] | None:
        """Convert a mouse (x, y) pixel position inside the floor plan to (row, col)."""
        px, py = pixel_pos
        if not self.area_rect.collidepoint(px, py):
            return None
        if not (
            self.origin_x <= px < self.origin_x + self.grid_width
            and self.origin_y <= py < self.origin_y + self.grid_height
        ):
            return None
        col = (px - self.origin_x) // self.cell_size
        row = (py - self.origin_y) // self.cell_size
        if self.grid.in_bounds(row, col):
            return (int(row), int(col))
        return None

    def draw(
        self,
        surface: pygame.Surface,
        explored_cells: set[tuple[int, int]] | list[tuple[int, int]] | None = None,
        path: list[tuple[int, int]] | None = None,
        stage_paths: tuple[list[tuple[int, int]], list[tuple[int, int]]] | None = None,
        package_at_pickup: bool = True,
        selection_mode: str | None = None,
        hover_cell: tuple[int, int] | None = None,
    ) -> None:
        """Render the complete 2D industrial warehouse floor plan within area_rect."""
        self._init_fonts()
        prev_clip = surface.get_clip()
        surface.set_clip(self.area_rect)

        try:
            floor_rect = pygame.Rect(
                self.origin_x,
                self.origin_y,
                self.grid_width,
                self.grid_height,
            )

            # 1. Subtle outer slab shadow + off-white warehouse floor
            pygame.draw.rect(surface, (235, 238, 236), floor_rect.move(2, 2), border_radius=2)
            pygame.draw.rect(surface, self.colors["floor"], floor_rect)

            # 2. Muted grey explored cells
            if explored_cells:
                self._draw_explored_cells(surface, explored_cells)

            # 3. Subtle path corridor tint
            if stage_paths is not None:
                leg1, leg2 = stage_paths
                self._draw_path_cells(surface, leg1, self.colors["path_leg1_fill"])
                self._draw_path_cells(surface, leg2, self.colors["path_leg2_fill"])
            elif path:
                self._draw_path_cells(surface, path, self.colors["path_leg1_fill"])

            # 4. Subtle floor grid markings & aisle navigation guides
            if self.show_grid_lines:
                self._draw_grid_lines(surface)
            self._draw_aisle_guides(surface)

            # 5. Coordinate indices & facility perimeter gates (Entry / Exit)
            self._draw_coordinates(surface)
            self._draw_facility_gates(surface, floor_rect)

            # 6. Storage racks (continuous rectangular bays), obstacles, and stations
            for row in range(self.grid.rows):
                for col in range(self.grid.cols):
                    kind = self.grid.get_cell_metadata(row, col)
                    cell_rect = self.grid_to_rect(row, col)

                    if kind == "rack":
                        self._draw_rack_cell(surface, row, col, cell_rect)
                    elif kind == "obstacle":
                        self._draw_obstacle_cell(surface, cell_rect)
                    elif kind == "start":
                        self._draw_start_cell(surface, cell_rect)
                    elif kind == "pickup":
                        self._draw_pickup_cell(surface, cell_rect, has_package=package_at_pickup)
                    elif kind == "dispatch":
                        self._draw_dispatch_cell(surface, cell_rect)

            # 7. Rack identifiers (R01-R08) and aisle labels (A1-A5, B1-B3)
            self._draw_facility_labels(surface)

            # 8. Thin planned route lines
            if stage_paths is not None:
                leg1, leg2 = stage_paths
                self._draw_path_line(surface, leg1, self.colors["blue"])
                self._draw_path_line(surface, leg2, self.colors["teal"])
            elif path:
                self._draw_path_line(surface, path, self.colors["blue"])

            # 9. Interactive position-selection hover highlight
            if selection_mode is not None and hover_cell is not None:
                self._draw_selection_hover(surface, selection_mode, hover_cell)

            # Outer facility boundary wall
            pygame.draw.rect(surface, self.colors["floor_border"], floor_rect, width=2)
        finally:
            surface.set_clip(prev_clip)

    def _draw_selection_hover(
        self,
        surface: pygame.Surface,
        selection_mode: str,
        hover_cell: tuple[int, int],
    ) -> None:
        """Highlight hovered map cell during dynamic Start/Pickup/Dispatch placement."""
        row, col = hover_cell
        rect = self.grid_to_rect(row, col).inflate(-2, -2)
        other_occupied = {
            "start": (self.grid.pickup_pos, self.grid.dispatch_pos),
            "pickup": (self.grid.start_pos, self.grid.dispatch_pos),
            "dispatch": (self.grid.start_pos, self.grid.pickup_pos),
        }
        is_valid = (
            self.grid.is_walkable(row, col)
            and hover_cell not in other_occupied.get(selection_mode, ())
        )
        if not is_valid:
            color = self.colors["invalid_red"]
        elif selection_mode == "start":
            color = self.colors["blue"]
        elif selection_mode == "pickup":
            color = self.colors["teal"]
        else:
            color = self.colors["amber"]

        pygame.draw.rect(surface, color, rect, width=2, border_radius=4)

    def _draw_explored_cells(
        self,
        surface: pygame.Surface,
        explored_cells: set[tuple[int, int]] | list[tuple[int, int]],
    ) -> None:
        """Shade explored walkable cells in muted grey."""
        for row, col in set(explored_cells):
            if self.grid.get_cell_metadata(row, col) != "walkable":
                continue
            tile = self.grid_to_rect(row, col).inflate(-2, -2)
            pygame.draw.rect(surface, self.colors["explored_fill"], tile, border_radius=2)
            pygame.draw.rect(surface, self.colors["explored_border"], tile, width=1, border_radius=2)

    def _draw_path_cells(
        self,
        surface: pygame.Surface,
        path: list[tuple[int, int]],
        fill_color: tuple[int, int, int],
    ) -> None:
        """Lightly tint walkable floor cells along the planned route."""
        for row, col in path:
            if self.grid.get_cell_metadata(row, col) != "walkable":
                continue
            tile = self.grid_to_rect(row, col).inflate(-2, -2)
            pygame.draw.rect(surface, fill_color, tile, border_radius=2)

    def _draw_path_line(
        self,
        surface: pygame.Surface,
        path: list[tuple[int, int]],
        line_color: tuple[int, int, int],
    ) -> None:
        """Draw a thin crisp navigation line along cell centers."""
        if len(path) < 2:
            return
        points = [self.grid_to_rect(row, col).center for row, col in path]
        pygame.draw.lines(surface, line_color, False, points, width=3)
        for pt in points[1:-1]:
            pygame.draw.circle(surface, line_color, pt, 2)

    def _draw_grid_lines(self, surface: pygame.Surface) -> None:
        """Draw subtle floor grid lines."""
        line_color = self.colors["grid_line"]
        x_end = self.origin_x + self.grid_width
        y_end = self.origin_y + self.grid_height

        for col in range(1, self.grid.cols):
            x = self.origin_x + col * self.cell_size
            pygame.draw.line(surface, line_color, (x, self.origin_y), (x, y_end), 1)

        for row in range(1, self.grid.rows):
            y = self.origin_y + row * self.cell_size
            pygame.draw.line(surface, line_color, (self.origin_x, y), (x_end, y), 1)

    def _draw_aisle_guides(self, surface: pygame.Surface) -> None:
        """Draw subtle dashed navigation lane guides along central corridors."""
        if self.grid.rows < 14 or self.grid.cols < 20:
            return

        # Horizontal aisle centerlines on rows 3, 6, 9, 12 and vertical cross-aisle cols 9-10
        lane_color = self.colors["lane_dash"]
        for row in (3, 6, 9, 12):
            y = self.origin_y + row * self.cell_size + self.cell_size // 2
            for x in range(self.origin_x + 8, self.origin_x + self.grid_width - 8, 16):
                pygame.draw.line(surface, lane_color, (x, y), (min(x + 7, self.origin_x + self.grid_width - 4), y), 1)

    def _draw_coordinates(self, surface: pygame.Surface) -> None:
        """Draw clean row and column coordinates along the perimeter."""
        for col in range(self.grid.cols):
            label = self._coord_font.render(str(col), True, self.colors["coord_text"])
            cx = self.origin_x + col * self.cell_size + self.cell_size // 2
            surface.blit(label, label.get_rect(center=(cx, self.origin_y - 10)))

        for row in range(self.grid.rows):
            label = self._coord_font.render(str(row), True, self.colors["coord_text"])
            cy = self.origin_y + row * self.cell_size + self.cell_size // 2
            surface.blit(label, label.get_rect(midright=(self.origin_x - 7, cy)))

    def _draw_facility_gates(self, surface: pygame.Surface, floor_rect: pygame.Rect) -> None:
        """Draw subtle industrial Entry / Exit bay markers on the facility perimeter."""
        if self.grid.rows < 14 or self.grid.cols < 20:
            return

        entry_rect = pygame.Rect(floor_rect.left - 3, self.origin_y + self.cell_size, 5, self.cell_size)
        pygame.draw.rect(surface, self.colors["blue"], entry_rect)
        entry_lbl = self._zone_font.render("ENTRY", True, self.colors["blue"])
        surface.blit(entry_lbl, (floor_rect.left + 4, self.origin_y + self.cell_size + 3))

        exit_rect = pygame.Rect(floor_rect.left - 3, self.origin_y + 12 * self.cell_size, 5, self.cell_size)
        pygame.draw.rect(surface, self.colors["amber"], exit_rect)
        exit_lbl = self._zone_font.render("EXIT", True, self.colors["amber"])
        surface.blit(exit_lbl, (floor_rect.left + 4, floor_rect.bottom - 13))

    def _draw_rack_cell(
        self,
        surface: pygame.Surface,
        row: int,
        col: int,
        cell_rect: pygame.Rect,
    ) -> None:
        """Draw a continuous industrial storage rack cell connected to adjacent rack bays."""
        left_is_rack = col > 0 and self.grid.get_cell_metadata(row, col - 1) == "rack"
        right_is_rack = col + 1 < self.grid.cols and self.grid.get_cell_metadata(row, col + 1) == "rack"

        left_pad = 0 if left_is_rack else 2
        right_pad = 0 if right_is_rack else 2
        rack_rect = pygame.Rect(
            cell_rect.x + left_pad,
            cell_rect.y + 3,
            cell_rect.width - left_pad - right_pad,
            cell_rect.height - 6,
        )

        pygame.draw.rect(surface, self.colors["rack_fill"], rack_rect)
        # Top and bottom rack beam rails
        pygame.draw.line(
            surface, self.colors["rack_border"],
            (rack_rect.left, rack_rect.top), (rack_rect.right - 1, rack_rect.top), 1,
        )
        pygame.draw.line(
            surface, self.colors["rack_border"],
            (rack_rect.left, rack_rect.bottom - 1), (rack_rect.right - 1, rack_rect.bottom - 1), 1,
        )
        # Subtle middle shelf beam
        mid_y = rack_rect.centery
        pygame.draw.line(
            surface, self.colors["rack_shelf"],
            (rack_rect.left + 1, mid_y), (rack_rect.right - 2, mid_y), 1,
        )
        # Vertical bay post dividers
        if not left_is_rack:
            pygame.draw.line(
                surface, self.colors["rack_border"],
                (rack_rect.left, rack_rect.top), (rack_rect.left, rack_rect.bottom - 1), 1,
            )
        else:
            pygame.draw.line(
                surface, self.colors["rack_shelf"],
                (rack_rect.left, rack_rect.top + 2), (rack_rect.left, rack_rect.bottom - 3), 1,
            )
        if not right_is_rack:
            pygame.draw.line(
                surface, self.colors["rack_border"],
                (rack_rect.right - 1, rack_rect.top), (rack_rect.right - 1, rack_rect.bottom - 1), 1,
            )

    def _draw_facility_labels(self, surface: pygame.Surface) -> None:
        """Draw rack bay identifiers (R01-R08) and aisle markers (A1-A5, B1-B3)."""
        if self.grid.rows < 14 or self.grid.cols < 20 or self.cell_size < 22:
            return

        # Rack bay labels centered over each 6-cell rack unit
        rack_specs = [
            ("R01", 2, 3, 8),
            ("R02", 2, 11, 16),
            ("R03", 5, 3, 8),
            ("R04", 5, 11, 16),
            ("R05", 8, 3, 8),
            ("R06", 8, 11, 16),
            ("R07", 11, 3, 8),
            ("R08", 11, 11, 16),
        ]
        for label_text, row, c_start, c_end in rack_specs:
            r1 = self.grid_to_rect(row, c_start)
            r2 = self.grid_to_rect(row, c_end)
            cx = (r1.left + r2.right) // 2
            cy = r1.centery
            lbl = self._zone_font.render(label_text, True, self.colors["text_primary"])
            pill = lbl.get_rect(center=(cx, cy)).inflate(8, 3)
            pygame.draw.rect(surface, self.colors["rack_label_bg"], pill, border_radius=3)
            surface.blit(lbl, lbl.get_rect(center=pill.center))

        # Horizontal aisle labels (A1-A5) along column 0
        aisle_rows = [("A1", 0), ("A2", 3), ("A3", 6), ("A4", 9), ("A5", 12)]
        for text, row in aisle_rows:
            cell = self.grid_to_rect(row, 0)
            lbl = self._zone_font.render(text, True, self.colors["coord_text"])
            surface.blit(lbl, lbl.get_rect(center=cell.center))

        # Vertical cross-aisle labels (B1-B3) along row 0
        cross_cols = [("B1", 1), ("B2", 9), ("B3", 18)]
        for text, col in cross_cols:
            cell = self.grid_to_rect(0, col)
            lbl = self._zone_font.render(text, True, self.colors["coord_text"])
            surface.blit(lbl, lbl.get_rect(center=cell.center))

    def _draw_obstacle_cell(self, surface: pygame.Surface, cell_rect: pygame.Rect) -> None:
        """Draw a restrained industrial obstacle pallet with amber safety trim."""
        obs_rect = cell_rect.inflate(-6, -6)
        pygame.draw.rect(surface, self.colors["obstacle_fill"], obs_rect, border_radius=3)
        pygame.draw.rect(surface, self.colors["obstacle_border"], obs_rect, width=1, border_radius=3)

        stripe = pygame.Rect(obs_rect.x + 2, obs_rect.y + 2, obs_rect.width - 4, 4)
        pygame.draw.rect(surface, self.colors["amber"], stripe, border_radius=1)

        pad = 6
        pygame.draw.line(
            surface, self.colors["obstacle_border"],
            (obs_rect.left + pad, obs_rect.top + pad + 2),
            (obs_rect.right - pad, obs_rect.bottom - pad), 1,
        )
        pygame.draw.line(
            surface, self.colors["obstacle_border"],
            (obs_rect.right - pad, obs_rect.top + pad + 2),
            (obs_rect.left + pad, obs_rect.bottom - pad), 1,
        )

    def _draw_start_cell(self, surface: pygame.Surface, cell_rect: pygame.Rect) -> None:
        """Draw the AGV charging/home dock."""
        pad_rect = cell_rect.inflate(-4, -4)
        pygame.draw.rect(surface, self.colors["start_fill"], pad_rect, border_radius=4)
        pygame.draw.rect(surface, self.colors["blue"], pad_rect, width=1, border_radius=4)
        if self.cell_size >= 26:
            lbl = self._zone_font.render("CHG", True, self.colors["blue"])
            surface.blit(lbl, lbl.get_rect(midtop=(pad_rect.centerx, pad_rect.top + 2)))

    def _draw_pickup_cell(
        self,
        surface: pygame.Surface,
        cell_rect: pygame.Rect,
        has_package: bool = True,
    ) -> None:
        """Draw the teal-green package pickup bay."""
        zone_rect = cell_rect.inflate(-4, -4)
        pygame.draw.rect(surface, self.colors["pickup_fill"], zone_rect, border_radius=4)
        pygame.draw.rect(surface, self.colors["teal"], zone_rect, width=2, border_radius=4)

        if has_package:
            box_size = max(9, self.cell_size // 3)
            box_rect = pygame.Rect(0, 0, box_size, box_size)
            box_rect.center = (zone_rect.centerx, zone_rect.centery - 4)
            pygame.draw.rect(surface, self.colors["teal"], box_rect, border_radius=2)
            pygame.draw.line(
                surface, self.colors["pickup_fill"],
                (box_rect.left + 2, box_rect.centery),
                (box_rect.right - 2, box_rect.centery), 1,
            )

        lbl = self._zone_font.render("PICK", True, self.colors["teal"])
        lbl_y = zone_rect.bottom - 8 if has_package else zone_rect.centery
        surface.blit(lbl, lbl.get_rect(center=(zone_rect.centerx, lbl_y)))

    def _draw_dispatch_cell(self, surface: pygame.Surface, cell_rect: pygame.Rect) -> None:
        """Draw the amber dispatch/unloading bay."""
        zone_rect = cell_rect.inflate(-4, -4)
        pygame.draw.rect(surface, self.colors["dispatch_fill"], zone_rect, border_radius=4)
        pygame.draw.rect(surface, self.colors["amber"], zone_rect, width=2, border_radius=4)

        cx = zone_rect.centerx
        cy = zone_rect.centery - 4
        arrow_pts = [
            (cx + 5, cy),
            (cx, cy - 4),
            (cx, cy - 1),
            (cx - 5, cy - 1),
            (cx - 5, cy + 2),
            (cx, cy + 2),
            (cx, cy + 5),
        ]
        pygame.draw.polygon(surface, self.colors["amber"], arrow_pts)

        lbl = self._zone_font.render("DISP", True, self.colors["amber"])
        surface.blit(lbl, lbl.get_rect(center=(zone_rect.centerx, zone_rect.bottom - 8)))
