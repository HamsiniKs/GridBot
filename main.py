"""
GridBot – Phase 1: 2D Warehouse Environment.

Main entry point that initializes Pygame, builds the 2D warehouse grid
and robot representation, and renders the clean simulation interface.
"""

import sys
import pygame

from environment.grid import WarehouseGrid
from environment.robot import Robot
from environment.warehouse import WarehouseRenderer

# Window configuration
WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 750
FPS = 60

# Clean light UI color palette
BG_COLOR = (244, 246, 249)          # Light grey background (#F4F6F9)
PANEL_BG = (255, 255, 255)          # White card/panel surface (#FFFFFF)
BORDER_COLOR = (220, 225, 232)      # Subtle panel border (#DCE1E8)
DIVIDER_COLOR = (238, 242, 246)     # Subtle row divider (#EEF2F6)
TEXT_PRIMARY = (31, 41, 55)         # Dark grey main text (#1F2937)
TEXT_SECONDARY = (107, 114, 128)    # Muted grey subtitle/labels (#6B7280)
ACCENT_BLUE = (37, 99, 235)         # Primary accent blue (#2563EB)
ACCENT_BLUE_LIGHT = (239, 246, 255) # Soft blue badge fill (#EFF6FF)
ACCENT_BLUE_BORDER = (191, 219, 254)
ACCENT_GREEN = (22, 163, 74)        # Pickup green (#16A34A)
ACCENT_ORANGE = (234, 88, 12)       # Dispatch orange (#EA580C)
BUTTON_BG = (248, 250, 252)
BUTTON_HOVER = (239, 246, 255)


class GridBotApp:
    """Manages the Pygame window, layout, events, and rendering loop."""

    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption("GridBot – Phase 1: 2D Warehouse Environment")

        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        self.clock = pygame.time.Clock()
        self.running = True

        # Initialize fonts
        self.font_title = pygame.font.SysFont("segoeui", 24, bold=True)
        self.font_subtitle = pygame.font.SysFont("segoeui", 13)
        self.font_badge = pygame.font.SysFont("segoeui", 13, bold=True)
        self.font_section = pygame.font.SysFont("segoeui", 16, bold=True)
        self.font_label = pygame.font.SysFont("segoeui", 13)
        self.font_value = pygame.font.SysFont("segoeui", 13, bold=True)
        self.font_small = pygame.font.SysFont("segoeui", 12)

        # Layout rectangles
        self.header_rect = pygame.Rect(0, 0, WINDOW_WIDTH, 74)
        self.warehouse_panel_rect = pygame.Rect(16, 90, 844, 644)
        self.info_panel_rect = pygame.Rect(876, 90, 308, 644)

        canvas_rect = pygame.Rect(
            self.warehouse_panel_rect.x + 12,
            self.warehouse_panel_rect.y + 48,
            self.warehouse_panel_rect.width - 24,
            self.warehouse_panel_rect.height - 60,
        )

        # Environment state
        self.grid = WarehouseGrid(rows=14, cols=20)
        self.warehouse = WarehouseRenderer(self.grid, canvas_rect)
        self.robot = Robot(start_pos=self.grid.start_pos, direction="RIGHT")

        # Interactive control buttons inside the side panel
        btn_x = self.info_panel_rect.x + 20
        btn_w = self.info_panel_rect.width - 40
        self.toggle_grid_btn = pygame.Rect(btn_x, 622, btn_w, 40)
        self.reset_btn = pygame.Rect(btn_x, 672, btn_w, 40)

    def handle_events(self) -> None:
        """Process window close, keyboard shortcuts, and button clicks."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_g:
                    self.warehouse.toggle_grid_lines()
                elif event.key == pygame.K_r:
                    self.reset_environment()

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.toggle_grid_btn.collidepoint(event.pos):
                    self.warehouse.toggle_grid_lines()
                elif self.reset_btn.collidepoint(event.pos):
                    self.reset_environment()

    def reset_environment(self) -> None:
        """Reset the warehouse grid and robot to their initial configuration."""
        self.grid.reset()
        self.robot.reset()

    def draw(self) -> None:
        """Render the complete application window."""
        self.screen.fill(BG_COLOR)

        self._draw_header()
        self._draw_warehouse_panel()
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
        icon_rect = pygame.Rect(20, 17, 40, 40)
        pygame.draw.rect(self.screen, ACCENT_BLUE, icon_rect, border_radius=8)
        visor = pygame.Rect(27, 26, 26, 12)
        pygame.draw.rect(self.screen, PANEL_BG, visor, border_radius=4)
        pygame.draw.circle(self.screen, TEXT_PRIMARY, (34, 32), 2)
        pygame.draw.circle(self.screen, TEXT_PRIMARY, (46, 32), 2)

        # Project title and subtitle
        title_surf = self.font_title.render("GridBot", True, TEXT_PRIMARY)
        subtitle_surf = self.font_subtitle.render(
            "Intelligent Warehouse Robot Simulation", True, TEXT_SECONDARY
        )
        self.screen.blit(title_surf, (74, 14))
        self.screen.blit(subtitle_surf, (74, 44))

        # Phase badge on the right
        badge_text = "Phase 1 – Environment Setup"
        badge_surf = self.font_badge.render(badge_text, True, ACCENT_BLUE)
        badge_w = badge_surf.get_width() + 28
        badge_h = 34
        badge_rect = pygame.Rect(WINDOW_WIDTH - badge_w - 20, 20, badge_w, badge_h)
        pygame.draw.rect(self.screen, ACCENT_BLUE_LIGHT, badge_rect, border_radius=17)
        pygame.draw.rect(self.screen, ACCENT_BLUE_BORDER, badge_rect, width=1, border_radius=17)
        self.screen.blit(badge_surf, badge_surf.get_rect(center=badge_rect.center))

    def _draw_warehouse_panel(self) -> None:
        """Draw the main warehouse visualization card and robot."""
        pygame.draw.rect(self.screen, PANEL_BG, self.warehouse_panel_rect, border_radius=10)
        pygame.draw.rect(
            self.screen, BORDER_COLOR, self.warehouse_panel_rect, width=1, border_radius=10
        )

        # Card header bar
        header_x = self.warehouse_panel_rect.x + 20
        header_y = self.warehouse_panel_rect.y + 14
        title_surf = self.font_section.render("2D Warehouse Layout", True, TEXT_PRIMARY)
        self.screen.blit(title_surf, (header_x, header_y))

        grid_state = "Grid: ON" if self.warehouse.show_grid_lines else "Grid: OFF"
        meta_surf = self.font_small.render(
            f"Top-Down Navigation View  •  {grid_state}", True, TEXT_SECONDARY
        )
        meta_rect = meta_surf.get_rect(
            topright=(self.warehouse_panel_rect.right - 20, header_y + 3)
        )
        self.screen.blit(meta_surf, meta_rect)

        pygame.draw.line(
            self.screen,
            DIVIDER_COLOR,
            (self.warehouse_panel_rect.x + 16, self.warehouse_panel_rect.y + 44),
            (self.warehouse_panel_rect.right - 16, self.warehouse_panel_rect.y + 44),
            1,
        )

        # Draw warehouse grid, stations, racks, obstacles, and robot
        self.warehouse.draw(self.screen)
        self.robot.draw(
            self.screen,
            self.warehouse.origin_x,
            self.warehouse.origin_y,
            self.warehouse.cell_size,
        )

    def _draw_info_panel(self) -> None:
        """Draw the right-hand environment info panel, legend, and basic controls."""
        pygame.draw.rect(self.screen, PANEL_BG, self.info_panel_rect, border_radius=10)
        pygame.draw.rect(self.screen, BORDER_COLOR, self.info_panel_rect, width=1, border_radius=10)

        x = self.info_panel_rect.x + 20
        right_x = self.info_panel_rect.right - 20
        y = self.info_panel_rect.y + 14

        # Section 1: Environment Info
        title_surf = self.font_section.render("Environment Info", True, TEXT_PRIMARY)
        self.screen.blit(title_surf, (x, y))
        y += 30
        pygame.draw.line(self.screen, DIVIDER_COLOR, (x, y), (right_x, y), 1)
        y += 14

        info_rows = [
            ("Robot Status", self.robot.status, ACCENT_BLUE),
            ("Robot Position", f"{self.robot.position}", TEXT_PRIMARY),
            ("Pickup Location", f"{self.grid.pickup_pos}", ACCENT_GREEN),
            ("Dispatch Location", f"{self.grid.dispatch_pos}", ACCENT_ORANGE),
            ("Warehouse Grid Size", f"{self.grid.rows} × {self.grid.cols}", TEXT_PRIMARY),
            ("Number of Obstacles", f"{self.grid.get_obstacle_count()}", TEXT_PRIMARY),
            ("Storage Rack Cells", f"{self.grid.get_rack_count()}", TEXT_PRIMARY),
            ("Walkable Cells", f"{self.grid.get_walkable_count()}", TEXT_PRIMARY),
        ]

        for label, value, value_color in info_rows:
            label_surf = self.font_label.render(label, True, TEXT_SECONDARY)
            value_surf = self.font_value.render(value, True, value_color)
            self.screen.blit(label_surf, (x, y))
            self.screen.blit(value_surf, value_surf.get_rect(topright=(right_x, y)))
            y += 28
            pygame.draw.line(self.screen, DIVIDER_COLOR, (x, y - 6), (right_x, y - 6), 1)

        # Section 2: Legend
        y += 10
        legend_title = self.font_section.render("Map Legend", True, TEXT_PRIMARY)
        self.screen.blit(legend_title, (x, y))
        y += 28

        legend_items = [
            ("Walkable Aisle", (248, 250, 252), (148, 163, 184)),
            ("Storage Rack (Blocked)", (100, 116, 139), (71, 85, 105)),
            ("Fixed Obstacle (Blocked)", (250, 204, 21), (71, 85, 105)),
            ("Robot Start / Bot", (37, 99, 235), (29, 78, 216)),
            ("Package Pickup", (220, 252, 231), (22, 163, 74)),
            ("Dispatch Station", (255, 237, 213), (234, 88, 12)),
        ]

        for name, fill_color, border_color in legend_items:
            swatch = pygame.Rect(x, y + 2, 16, 16)
            pygame.draw.rect(self.screen, fill_color, swatch, border_radius=4)
            pygame.draw.rect(self.screen, border_color, swatch, width=1, border_radius=4)

            text_surf = self.font_label.render(name, True, TEXT_PRIMARY)
            self.screen.blit(text_surf, (x + 26, y))
            y += 24

        # Section 3: Basic Controls
        ctrl_title = self.font_section.render("Controls", True, TEXT_PRIMARY)
        self.screen.blit(ctrl_title, (x, self.toggle_grid_btn.y - 28))

        mouse_pos = pygame.mouse.get_pos()
        grid_label = (
            "Hide Grid Lines  [G]"
            if self.warehouse.show_grid_lines
            else "Show Grid Lines  [G]"
        )
        self._draw_button(self.toggle_grid_btn, grid_label, mouse_pos)
        self._draw_button(self.reset_btn, "Reset Environment  [R]", mouse_pos)

    def _draw_button(
        self,
        rect: pygame.Rect,
        text: str,
        mouse_pos: tuple[int, int],
    ) -> None:
        """Draw a clean interactive button."""
        hovered = rect.collidepoint(mouse_pos)
        bg = BUTTON_HOVER if hovered else BUTTON_BG
        border = ACCENT_BLUE if hovered else BORDER_COLOR
        text_color = ACCENT_BLUE if hovered else TEXT_PRIMARY

        pygame.draw.rect(self.screen, bg, rect, border_radius=8)
        pygame.draw.rect(self.screen, border, rect, width=1, border_radius=8)

        label = self.font_value.render(text, True, text_color)
        self.screen.blit(label, label.get_rect(center=rect.center))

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
