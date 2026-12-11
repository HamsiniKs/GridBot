"""
Simulation visualization helpers for GridBot Phase 3.

Draws active mission status banners, package state indicators at pickup/dispatch,
and smooth path-progress visual cues on top of the warehouse layout.
"""

import pygame

from environment.warehouse import WarehouseRenderer
from simulation.movement import SimulationController


class SimulationVisualizer:
    """Renders simulation-level overlays such as status banners and package indicators."""

    def __init__(self) -> None:
        self._banner_font = None
        self._badge_font = None

    def _init_fonts(self) -> None:
        """Lazily initialize fonts after Pygame initialization."""
        if self._banner_font is None:
            self._banner_font = pygame.font.SysFont("segoeui", 12, bold=True)
        if self._badge_font is None:
            self._badge_font = pygame.font.SysFont("segoeui", 10, bold=True)

    def draw_status_banner(
        self,
        surface: pygame.Surface,
        banner_rect: pygame.Rect,
        sim: SimulationController,
    ) -> None:
        """Draw a clean status strip showing live leg/pickup/delivery progress."""
        self._init_fonts()
        snap = sim.get_snapshot()

        if sim.state == "DELIVERED":
            bg = (220, 252, 231)
            border = (134, 239, 172)
            text_color = (21, 128, 61)
        elif sim.state == "PAUSED":
            bg = (254, 249, 195)
            border = (253, 224, 71)
            text_color = (161, 98, 7)
        elif sim.state in ("MOVING_TO_PICKUP", "PICKING_UP", "MOVING_TO_DISPATCH"):
            bg = (239, 246, 255)
            border = (191, 219, 254)
            text_color = (29, 78, 216)
        elif sim.active_result is not None and not sim.active_result.found:
            bg = (254, 242, 242)
            border = (254, 202, 202)
            text_color = (185, 28, 28)
        else:
            bg = (248, 250, 252)
            border = (220, 225, 232)
            text_color = (75, 85, 99)

        pygame.draw.rect(surface, bg, banner_rect, border_radius=6)
        pygame.draw.rect(surface, border, banner_rect, width=1, border_radius=6)

        msg_surf = self._banner_font.render(snap.delivery_message, True, text_color)
        surface.blit(msg_surf, (banner_rect.x + 12, banner_rect.y + 6))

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
            pygame.draw.rect(surface, (22, 163, 74), badge_rect, border_radius=3)
            pygame.draw.rect(surface, (255, 255, 255), badge_rect, width=1, border_radius=3)
            cx, cy = badge_rect.center
            pygame.draw.lines(
                surface,
                (255, 255, 255),
                False,
                [(cx - 3, cy), (cx - 1, cy + 3), (cx + 4, cy - 3)],
                width=2,
            )
