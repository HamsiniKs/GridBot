"""
Simulation visualization helpers for GridBot Phase 3.

Draws active mission status banners, package state indicators at pickup/dispatch,
and smooth path-progress visual cues on top of the warehouse layout.
"""

import pygame

from environment.fonts import get_font
from environment.warehouse import WarehouseRenderer
from simulation.movement import SimulationController


class SimulationVisualizer:
    """Renders simulation-level overlays such as status banners and package indicators."""

    def __init__(self) -> None:
        self._banner_font = None

    def _init_fonts(self) -> None:
        """Lazily initialize Inter fonts after Pygame initialization."""
        if self._banner_font is None:
            self._banner_font = get_font("medium", 12)

    def draw_status_banner(
        self,
        surface: pygame.Surface,
        banner_rect: pygame.Rect,
        sim: SimulationController,
        override_notice: tuple[str, str] | None = None,
    ) -> None:
        """Draw a clean status strip showing live mission progress or selection prompts."""
        self._init_fonts()
        snap = sim.get_snapshot()

        if override_notice is not None:
            kind, message = override_notice
            if kind == "error":
                bg, border, text_color = (250, 237, 237), (229, 180, 180), (168, 52, 52)
            elif kind == "success":
                bg, border, text_color = (234, 243, 239), (176, 207, 192), (55, 114, 89)
            else:
                bg, border, text_color = (233, 241, 246), (183, 209, 224), (40, 106, 145)
        else:
            message = snap.delivery_message
            if sim.state == "DELIVERED":
                bg, border, text_color = (234, 243, 239), (176, 207, 192), (55, 114, 89)
            elif sim.state == "PAUSED":
                bg, border, text_color = (249, 241, 228), (229, 199, 148), (154, 107, 36)
            elif sim.state in ("MOVING_TO_PICKUP", "PICKING_UP", "MOVING_TO_DISPATCH"):
                bg, border, text_color = (233, 241, 246), (183, 209, 224), (40, 106, 145)
            elif sim.active_result is not None and not sim.active_result.found:
                bg, border, text_color = (250, 237, 237), (229, 180, 180), (168, 52, 52)
            else:
                bg, border, text_color = (250, 251, 250), (225, 231, 229), (104, 119, 128)

        pygame.draw.rect(surface, bg, banner_rect, border_radius=8)
        pygame.draw.rect(surface, border, banner_rect, width=1, border_radius=8)

        msg_surf = self._banner_font.render(message, True, text_color)
        surface.blit(msg_surf, (banner_rect.x + 12, banner_rect.y + (banner_rect.height - msg_surf.get_height()) // 2))

        pkg_text = f"Package: {snap.package_status}"
        pkg_surf = self._banner_font.render(pkg_text, True, text_color)
        surface.blit(
            pkg_surf,
            pkg_surf.get_rect(midright=(banner_rect.right - 12, banner_rect.centery)),
        )

    def draw_station_package_badges(
        self,
        surface: pygame.Surface,
        renderer: WarehouseRenderer,
        sim: SimulationController,
    ) -> None:
        """Show a small delivered package badge on the dispatch station once delivered."""
        self._init_fonts()
        if sim.package_status == "Delivered":
            disp_rect = renderer.grid_to_rect(*renderer.grid.dispatch_pos)
            badge_rect = pygame.Rect(0, 0, 14, 14)
            badge_rect.topright = (disp_rect.right - 3, disp_rect.top + 3)
            pygame.draw.rect(surface, (67, 134, 106), badge_rect, border_radius=3)
            pygame.draw.rect(surface, (255, 255, 255), badge_rect, width=1, border_radius=3)
            cx, cy = badge_rect.center
            pygame.draw.lines(
                surface,
                (255, 255, 255),
                False,
                [(cx - 3, cy), (cx - 1, cy + 3), (cx + 4, cy - 3)],
                width=2,
            )
