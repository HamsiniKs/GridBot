"""
Warehouse visualization module for GridBot Phase 1.

Draws the 2D warehouse floor, grid lines, storage racks, aisles,
fixed obstacles, pickup station, dispatch station, and coordinate guides.
"""

import pygame

from environment.grid import WarehouseGrid


class WarehouseRenderer:
    """Renders the 2D top-down warehouse layout from a WarehouseGrid."""

    def __init__(self, grid: WarehouseGrid, area_rect: pygame.Rect) -> None:
        self.grid = grid
        self.area_rect = area_rect
        self.show_grid_lines = True

        # Compute centered cell size that fits comfortably inside area_rect
        padding_x = 28
        padding_y = 26
        avail_w = self.area_rect.width - padding_x * 2
        avail_h = self.area_rect.height - padding_y * 2

        self.cell_size = min(avail_w // self.grid.cols, avail_h // self.grid.rows)
        self.grid_width = self.cell_size * self.grid.cols
        self.grid_height = self.cell_size * self.grid.rows

        self.origin_x = self.area_rect.x + (self.area_rect.width - self.grid_width) // 2 + 8
        self.origin_y = self.area_rect.y + (self.area_rect.height - self.grid_height) // 2 + 8

        # Clean, light warehouse color palette
        self.colors = {
            "floor": (248, 250, 252),           # Light off-white floor (#F8FAFC)
            "floor_border": (148, 163, 184),    # Warehouse wall border (#94A3B8)
            "grid_line": (226, 232, 240),       # Subtle grey grid lines (#E2E8F0)
            "coord_text": (100, 116, 139),      # Muted slate coordinates (#64748B)
            "rack_fill": (100, 116, 139),       # Muted slate-blue rack (#64748B)
            "rack_border": (71, 85, 105),       # Rack outline (#475569)
            "rack_shelf": (148, 163, 184),      # Internal shelf divider (#94A3B8)
            "obstacle_fill": (226, 232, 240),   # Light slate obstacle base (#E2E8F0)
            "obstacle_border": (71, 85, 105),   # Obstacle frame (#475569)
            "safety_yellow": (250, 204, 21),    # Safety yellow markings (#FACC15)
            "safety_amber": (202, 138, 4),      # Darker yellow trim (#CA8A04)
            "start_fill": (219, 234, 254),      # Soft blue start tile (#DBEAFE)
            "start_border": (59, 130, 246),     # Blue border (#3B82F6)
            "pickup_fill": (220, 252, 231),     # Soft green pickup zone (#DCFCE7)
            "pickup_border": (22, 163, 74),     # Green accent (#16A34A)
            "dispatch_fill": (255, 237, 213),   # Soft orange dispatch zone (#FFEDD5)
            "dispatch_border": (234, 88, 12),   # Orange accent (#EA580C)
            "explored_fill": (254, 243, 199),   # Soft amber explored cell (#FEF3C7)
            "explored_border": (252, 211, 77),  # Subtle gold explored border (#FCD34D)
            "path_leg1_fill": (219, 234, 254),  # Soft blue stage-1 path tile (#DBEAFE)
            "path_leg1_line": (37, 99, 235),    # Primary blue stage-1 route (#2563EB)
            "path_leg2_fill": (224, 231, 255),  # Soft indigo stage-2 path tile (#E0E7FF)
            "path_leg2_line": (79, 70, 229),    # Indigo stage-2 route (#4F46E5)
            "text_dark": (31, 41, 55),          # Dark grey text (#1F2937)
        }

        self._coord_font = None
        self._zone_font = None

    def _init_fonts(self) -> None:
        """Lazily initialize fonts after pygame.init()."""
        if self._coord_font is None:
            self._coord_font = pygame.font.SysFont("segoeui", 11)
        if self._zone_font is None:
            self._zone_font = pygame.font.SysFont("segoeui", 9, bold=True)

    def toggle_grid_lines(self) -> bool:
        """Toggle visibility of internal grid lines and return the new state."""
        self.show_grid_lines = not self.show_grid_lines
        return self.show_grid_lines

    def grid_to_rect(self, row: int, col: int) -> pygame.Rect:
        """Convert (row, col) grid coordinates to a Pygame pixel rectangle."""
        x = self.origin_x + col * self.cell_size
        y = self.origin_y + row * self.cell_size
        return pygame.Rect(x, y, self.cell_size, self.cell_size)

    def draw(
        self,
        surface: pygame.Surface,
        explored_cells: set[tuple[int, int]] | list[tuple[int, int]] | None = None,
        path: list[tuple[int, int]] | None = None,
        stage_paths: tuple[list[tuple[int, int]], list[tuple[int, int]]] | None = None,
        package_at_pickup: bool = True,
    ) -> None:
        """Render the 2D warehouse floor, optional search overlays, stations, and obstacles."""
        self._init_fonts()

        floor_rect = pygame.Rect(
            self.origin_x,
            self.origin_y,
            self.grid_width,
            self.grid_height,
        )

        # 1. Warehouse floor
        pygame.draw.rect(surface, self.colors["floor"], floor_rect)

        # 2. Explored cells overlay (underneath path and station markers)
        if explored_cells:
            self._draw_explored_cells(surface, explored_cells)

        # 3. Path cell highlights
        if stage_paths is not None:
            leg1, leg2 = stage_paths
            self._draw_path_cells(surface, leg1, self.colors["path_leg1_fill"])
            self._draw_path_cells(surface, leg2, self.colors["path_leg2_fill"])
        elif path:
            self._draw_path_cells(surface, path, self.colors["path_leg1_fill"])

        # 4. Optional grid lines across walkable aisles
        if self.show_grid_lines:
            self._draw_grid_lines(surface)

        # 5. Coordinate axis numbers (rows on left, columns on top)
        self._draw_coordinates(surface)

        # 6. Draw each cell according to its grid metadata
        for row in range(self.grid.rows):
            for col in range(self.grid.cols):
                kind = self.grid.get_cell_metadata(row, col)
                cell_rect = self.grid_to_rect(row, col)

                if kind == "rack":
                    self._draw_rack_cell(surface, cell_rect)
                elif kind == "obstacle":
                    self._draw_obstacle_cell(surface, cell_rect)
                elif kind == "start":
                    self._draw_start_cell(surface, cell_rect)
                elif kind == "pickup":
                    self._draw_pickup_cell(surface, cell_rect, has_package=package_at_pickup)
                elif kind == "dispatch":
                    self._draw_dispatch_cell(surface, cell_rect)

        # 7. Crisp path route lines connecting cell centers
        if stage_paths is not None:
            leg1, leg2 = stage_paths
            self._draw_path_line(surface, leg1, self.colors["path_leg1_line"])
            self._draw_path_line(surface, leg2, self.colors["path_leg2_line"])
        elif path:
            self._draw_path_line(surface, path, self.colors["path_leg1_line"])

        # Outer perimeter border drawn last so edges stay crisp
        pygame.draw.rect(surface, self.colors["floor_border"], floor_rect, width=2)

    def _draw_explored_cells(
        self,
        surface: pygame.Surface,
        explored_cells: set[tuple[int, int]] | list[tuple[int, int]],
    ) -> None:
        """Shade explored walkable cells distinctly from unvisited aisles."""
        for row, col in set(explored_cells):
            if self.grid.get_cell_metadata(row, col) != "walkable":
                continue
            tile = self.grid_to_rect(row, col).inflate(-4, -4)
            pygame.draw.rect(surface, self.colors["explored_fill"], tile, border_radius=4)
            pygame.draw.rect(surface, self.colors["explored_border"], tile, width=1, border_radius=4)

    def _draw_path_cells(
        self,
        surface: pygame.Surface,
        path: list[tuple[int, int]],
        fill_color: tuple[int, int, int],
    ) -> None:
        """Highlight walkable tiles along the reconstructed path."""
        for row, col in path:
            if self.grid.get_cell_metadata(row, col) != "walkable":
                continue
            tile = self.grid_to_rect(row, col).inflate(-4, -4)
            pygame.draw.rect(surface, fill_color, tile, border_radius=4)

    def _draw_path_line(
        self,
        surface: pygame.Surface,
        path: list[tuple[int, int]],
        line_color: tuple[int, int, int],
    ) -> None:
        """Draw a continuous path line and subtle step nodes through cell centers."""
        if len(path) < 2:
            return

        points = [self.grid_to_rect(row, col).center for row, col in path]
        pygame.draw.lines(surface, line_color, False, points, width=4)
        for pt in points[1:-1]:
            pygame.draw.circle(surface, line_color, pt, 3)

    def _draw_grid_lines(self, surface: pygame.Surface) -> None:
        """Draw subtle horizontal and vertical grid lines."""
        line_color = self.colors["grid_line"]
        x_end = self.origin_x + self.grid_width
        y_end = self.origin_y + self.grid_height

        for col in range(1, self.grid.cols):
            x = self.origin_x + col * self.cell_size
            pygame.draw.line(surface, line_color, (x, self.origin_y), (x, y_end), 1)

        for row in range(1, self.grid.rows):
            y = self.origin_y + row * self.cell_size
            pygame.draw.line(surface, line_color, (self.origin_x, y), (x_end, y), 1)

    def _draw_coordinates(self, surface: pygame.Surface) -> None:
        """Draw row and column index numbers around the warehouse perimeter."""
        for col in range(self.grid.cols):
            label = self._coord_font.render(str(col), True, self.colors["coord_text"])
            cx = self.origin_x + col * self.cell_size + self.cell_size // 2
            rect = label.get_rect(center=(cx, self.origin_y - 11))
            surface.blit(label, rect)

        for row in range(self.grid.rows):
            label = self._coord_font.render(str(row), True, self.colors["coord_text"])
            cy = self.origin_y + row * self.cell_size + self.cell_size // 2
            rect = label.get_rect(midright=(self.origin_x - 8, cy))
            surface.blit(label, rect)

    def _draw_rack_cell(self, surface: pygame.Surface, cell_rect: pygame.Rect) -> None:
        """Draw a storage rack cell in muted blue-grey with shelf detail."""
        rack_rect = cell_rect.inflate(-4, -4)
        pygame.draw.rect(surface, self.colors["rack_fill"], rack_rect, border_radius=4)
        pygame.draw.rect(surface, self.colors["rack_border"], rack_rect, width=1, border_radius=4)

        # Simple top-down shelf compartments
        mid_y = rack_rect.centery
        pygame.draw.line(
            surface,
            self.colors["rack_shelf"],
            (rack_rect.left + 4, mid_y),
            (rack_rect.right - 4, mid_y),
            2,
        )

    def _draw_obstacle_cell(self, surface: pygame.Surface, cell_rect: pygame.Rect) -> None:
        """Draw a fixed obstacle (pallet/barrier) with yellow safety markings."""
        obs_rect = cell_rect.inflate(-6, -6)
        pygame.draw.rect(surface, self.colors["obstacle_fill"], obs_rect, border_radius=4)
        pygame.draw.rect(surface, self.colors["obstacle_border"], obs_rect, width=2, border_radius=4)

        # Yellow safety bar along the top edge
        stripe_rect = pygame.Rect(obs_rect.x + 2, obs_rect.y + 2, obs_rect.width - 4, 5)
        pygame.draw.rect(surface, self.colors["safety_yellow"], stripe_rect, border_radius=2)

        # Crisp diagonal X inside the crate so obstacles are unmistakable
        pad = 7
        pygame.draw.line(
            surface,
            self.colors["obstacle_border"],
            (obs_rect.left + pad, obs_rect.top + pad + 3),
            (obs_rect.right - pad, obs_rect.bottom - pad),
            2,
        )
        pygame.draw.line(
            surface,
            self.colors["obstacle_border"],
            (obs_rect.right - pad, obs_rect.top + pad + 3),
            (obs_rect.left + pad, obs_rect.bottom - pad),
            2,
        )

    def _draw_start_cell(self, surface: pygame.Surface, cell_rect: pygame.Rect) -> None:
        """Draw the robot starting pad."""
        pad_rect = cell_rect.inflate(-4, -4)
        pygame.draw.rect(surface, self.colors["start_fill"], pad_rect, border_radius=5)
        pygame.draw.rect(surface, self.colors["start_border"], pad_rect, width=2, border_radius=5)

    def _draw_pickup_cell(
        self,
        surface: pygame.Surface,
        cell_rect: pygame.Rect,
        has_package: bool = True,
    ) -> None:
        """Draw the green package pickup station with yellow safety corner markings."""
        zone_rect = cell_rect.inflate(-4, -4)
        pygame.draw.rect(surface, self.colors["pickup_fill"], zone_rect, border_radius=5)
        pygame.draw.rect(surface, self.colors["pickup_border"], zone_rect, width=2, border_radius=5)

        # Yellow safety indicator bar at the bottom of the loading bay
        safety_bar = pygame.Rect(zone_rect.x + 4, zone_rect.bottom - 5, zone_rect.width - 8, 3)
        pygame.draw.rect(surface, self.colors["safety_yellow"], safety_bar, border_radius=1)

        if has_package:
            # Small package box icon waiting to be collected
            box_size = max(10, self.cell_size // 3)
            box_rect = pygame.Rect(0, 0, box_size, box_size)
            box_rect.center = (zone_rect.centerx, zone_rect.centery - 5)
            pygame.draw.rect(surface, self.colors["pickup_border"], box_rect, border_radius=2)
            pygame.draw.line(
                surface,
                self.colors["pickup_fill"],
                (box_rect.left + 2, box_rect.centery),
                (box_rect.right - 2, box_rect.centery),
                1,
            )

        # Micro label
        label = self._zone_font.render("PICK", True, self.colors["pickup_border"])
        label_y = zone_rect.bottom - 11 if has_package else zone_rect.centery - 1
        label_rect = label.get_rect(center=(zone_rect.centerx, label_y))
        surface.blit(label, label_rect)

    def _draw_dispatch_cell(self, surface: pygame.Surface, cell_rect: pygame.Rect) -> None:
        """Draw the orange dispatch station with yellow safety bay markings."""
        zone_rect = cell_rect.inflate(-4, -4)
        pygame.draw.rect(surface, self.colors["dispatch_fill"], zone_rect, border_radius=5)
        pygame.draw.rect(surface, self.colors["dispatch_border"], zone_rect, width=2, border_radius=5)

        # Yellow safety indicator bar at the top of the dispatch bay
        safety_bar = pygame.Rect(zone_rect.x + 4, zone_rect.y + 3, zone_rect.width - 8, 3)
        pygame.draw.rect(surface, self.colors["safety_yellow"], safety_bar, border_radius=1)

        # Simple outward dispatch arrow icon
        cx = zone_rect.centerx
        cy = zone_rect.centery - 2
        arrow_pts = [
            (cx + 6, cy),
            (cx, cy - 5),
            (cx, cy - 2),
            (cx - 6, cy - 2),
            (cx - 6, cy + 2),
            (cx, cy + 2),
            (cx, cy + 5),
        ]
        pygame.draw.polygon(surface, self.colors["dispatch_border"], arrow_pts)

        # Micro label
        label = self._zone_font.render("DISP", True, self.colors["dispatch_border"])
        label_rect = label.get_rect(center=(zone_rect.centerx, zone_rect.bottom - 9))
        surface.blit(label, label_rect)
