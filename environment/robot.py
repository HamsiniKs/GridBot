"""
Industrial AGV (Automated Guided Vehicle) entity representation for GridBot.

Stores the AGV's grid position, continuous render position, facing direction,
battery/cargo state, and draws a compact industrial vehicle icon on the map.
"""

import pygame

from environment.fonts import get_font


class Robot:
    """Represents the warehouse AGV (AGV-01) and renders its industrial top-down icon."""

    def __init__(
        self,
        start_pos: tuple[int, int] = (1, 1),
        direction: str = "RIGHT",
        robot_id: str = "AGV-01",
    ) -> None:
        self.robot_id = robot_id
        self.start_pos = start_pos
        self.position = start_pos
        self.render_pos = (float(start_pos[0]), float(start_pos[1]))
        self.direction = direction
        self.status = "Idle"
        self.carrying_package = False

        # Refined industrial palette (Section 6)
        self.body_color = (40, 106, 145)       # Primary blue (#286A91)
        self.body_trim = (31, 84, 116)
        self.deck_color = (236, 241, 244)
        self.indicator_color = (255, 255, 255)
        self.halo_color = (40, 106, 145)
        self.package_fill = (67, 134, 106)     # Success green (#43866A)
        self.package_border = (255, 255, 255)
        self.text_primary = (38, 52, 59)       # Dark text (#26343B)

        self._id_font = None

    def reset(self) -> None:
        """Reset the AGV to its starting dock, direction, and idle state."""
        self.position = self.start_pos
        self.render_pos = (float(self.start_pos[0]), float(self.start_pos[1]))
        self.direction = "RIGHT"
        self.status = "Idle"
        self.carrying_package = False

    def _get_font(self) -> pygame.font.Font:
        """Return Inter SemiBold compact ID label font."""
        if self._id_font is None:
            self._id_font = get_font("semibold", 9)
        return self._id_font

    def draw(
        self,
        surface: pygame.Surface,
        origin_x: int,
        origin_y: int,
        cell_size: int,
    ) -> None:
        """Draw the compact industrial AGV centered at its continuous render_pos."""
        row_f, col_f = self.render_pos
        center_x = int(round(origin_x + col_f * cell_size + cell_size / 2))
        center_y = int(round(origin_y + row_f * cell_size + cell_size / 2))

        # Subtle outer tracking ring distinguishing AGV position from route lines
        ring_radius = max(12, int(cell_size * 0.46))
        pygame.draw.circle(surface, (214, 228, 236), (center_x, center_y), ring_radius)
        pygame.draw.circle(surface, self.halo_color, (center_x, center_y), ring_radius, width=1)

        # Compact industrial AGV rectangular chassis oriented along travel axis
        if self.direction in ("LEFT", "RIGHT"):
            body_w = max(18, int(cell_size * 0.72))
            body_h = max(14, int(cell_size * 0.56))
        else:
            body_w = max(14, int(cell_size * 0.56))
            body_h = max(18, int(cell_size * 0.72))

        body_rect = pygame.Rect(0, 0, body_w, body_h)
        body_rect.center = (center_x, center_y)

        # Subtle drop shadow
        shadow_rect = body_rect.move(0, 2)
        pygame.draw.rect(surface, (206, 212, 214), shadow_rect, border_radius=5)

        # Main chassis
        pygame.draw.rect(surface, self.body_color, body_rect, border_radius=5)
        pygame.draw.rect(surface, self.body_trim, body_rect, width=1, border_radius=5)

        # Inner cargo bay plate
        deck_rect = body_rect.inflate(-6, -6)
        pygame.draw.rect(surface, self.deck_color, deck_rect, border_radius=3)

        # Carried parcel indicator on the cargo deck after pickup
        if self.carrying_package:
            pkg_rect = deck_rect.inflate(-2, -2)
            pygame.draw.rect(surface, self.package_fill, pkg_rect, border_radius=2)
            pygame.draw.rect(surface, self.package_border, pkg_rect, width=1, border_radius=2)

        # Crisp front directional indicator triangle
        self._draw_direction_indicator(surface, body_rect)

        # Compact AGV-01 tag just below the vehicle when space permits
        if cell_size >= 26:
            font = self._get_font()
            tag_surf = font.render(self.robot_id, True, self.text_primary)
            tag_rect = tag_surf.get_rect(midtop=(center_x, body_rect.bottom + 2))
            tag_bg = tag_rect.inflate(6, 1)
            pygame.draw.rect(surface, (255, 255, 255), tag_bg, border_radius=3)
            pygame.draw.rect(surface, (225, 229, 227), tag_bg, width=1, border_radius=3)
            surface.blit(tag_surf, tag_rect)

    def _draw_direction_indicator(
        self,
        surface: pygame.Surface,
        body_rect: pygame.Rect,
    ) -> None:
        """Draw a compact front heading chevron on the AGV chassis."""
        cx, cy = body_rect.center
        half = 4

        if self.direction == "RIGHT":
            pts = [(body_rect.right - 2, cy), (body_rect.right - 7, cy - half), (body_rect.right - 7, cy + half)]
        elif self.direction == "LEFT":
            pts = [(body_rect.left + 2, cy), (body_rect.left + 7, cy - half), (body_rect.left + 7, cy + half)]
        elif self.direction == "UP":
            pts = [(cx, body_rect.top + 2), (cx - half, body_rect.top + 7), (cx + half, body_rect.top + 7)]
        else:  # DOWN
            pts = [(cx, body_rect.bottom - 2), (cx - half, body_rect.bottom - 7), (cx + half, body_rect.bottom - 7)]

        pygame.draw.polygon(surface, self.body_trim, pts)
        pygame.draw.polygon(surface, self.indicator_color, pts, width=1)
