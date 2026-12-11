"""
Robot entity representation for GridBot Phase 1.

Stores the robot's initial grid position, status, facing direction,
and handles drawing the 2D robot icon on the warehouse grid.
"""

import pygame


class Robot:
    """Represents the warehouse robot and renders its 2D icon."""

    def __init__(
        self,
        start_pos: tuple[int, int] = (1, 1),
        direction: str = "RIGHT",
    ) -> None:
        self.start_pos = start_pos
        self.position = start_pos
        self.render_pos = (float(start_pos[0]), float(start_pos[1]))
        self.direction = direction
        self.status = "Idle"
        self.carrying_package = False

        # Clean, friendly light-theme palette
        self.body_color = (37, 99, 235)       # Primary blue (#2563EB)
        self.border_color = (29, 78, 216)     # Darker blue border (#1D4ED8)
        self.visor_color = (255, 255, 255)    # White face plate
        self.eye_color = (31, 41, 55)         # Dark grey eyes
        self.indicator_color = (250, 204, 21) # Yellow direction pointer (#FACC15)
        self.package_fill = (22, 163, 74)     # Green carried parcel (#16A34A)
        self.package_border = (255, 255, 255)
        self.label_bg = (255, 255, 255)
        self.label_text = (31, 41, 55)

        self._label_font = None

    def reset(self) -> None:
        """Reset the robot to its initial position, direction, and idle status."""
        self.position = self.start_pos
        self.render_pos = (float(self.start_pos[0]), float(self.start_pos[1]))
        self.direction = "RIGHT"
        self.status = "Idle"
        self.carrying_package = False

    def _get_font(self) -> pygame.font.Font:
        """Lazily initialize the small label font after Pygame font init."""
        if self._label_font is None:
            self._label_font = pygame.font.SysFont("segoeui", 8, bold=True)
        return self._label_font

    def draw(
        self,
        surface: pygame.Surface,
        origin_x: int,
        origin_y: int,
        cell_size: int,
    ) -> None:
        """Draw the robot smoothly centered at its continuous render_pos."""
        row_f, col_f = self.render_pos
        center_x = int(round(origin_x + col_f * cell_size + cell_size / 2))
        center_y = int(round(origin_y + row_f * cell_size + cell_size / 2))

        # Subtle halo ring distinguishing robot position from planned route line
        halo_radius = int(cell_size * 0.48)
        pygame.draw.circle(surface, (191, 219, 254), (center_x, center_y), halo_radius, width=2)

        # Soft ground shadow
        shadow_rect = pygame.Rect(0, 0, int(cell_size * 0.76), int(cell_size * 0.76))
        shadow_rect.center = (center_x, center_y + 2)
        pygame.draw.rect(surface, (203, 213, 225), shadow_rect, border_radius=8)

        # Compact rounded robot chassis
        body_size = int(cell_size * 0.76)
        body_rect = pygame.Rect(0, 0, body_size, body_size)
        body_rect.center = (center_x, center_y)
        pygame.draw.rect(surface, self.body_color, body_rect, border_radius=7)
        pygame.draw.rect(surface, self.border_color, body_rect, width=2, border_radius=7)

        # Friendly white visor/face window
        visor_w = int(body_size * 0.64)
        visor_h = int(body_size * 0.34)
        visor_rect = pygame.Rect(0, 0, visor_w, visor_h)
        visor_rect.center = (center_x, body_rect.top + int(body_size * 0.34))
        pygame.draw.rect(surface, self.visor_color, visor_rect, border_radius=4)

        # Two friendly eyes on the visor
        eye_y = visor_rect.centery
        eye_offset_x = max(3, visor_w // 4)
        eye_radius = max(2, cell_size // 18)
        pygame.draw.circle(surface, self.eye_color, (center_x - eye_offset_x, eye_y), eye_radius)
        pygame.draw.circle(surface, self.eye_color, (center_x + eye_offset_x, eye_y), eye_radius)

        # Clearly visible direction indicator arrow
        self._draw_direction_indicator(surface, body_rect)

        # Small "BOT" badge on the lower chassis
        font = self._get_font()
        badge_surf = font.render("BOT", True, self.visor_color)
        badge_rect = badge_surf.get_rect(center=(center_x, body_rect.bottom - 6))
        surface.blit(badge_surf, badge_rect)

        # Carried package parcel badge when robot has collected package
        if self.carrying_package:
            pkg_size = max(10, cell_size // 3)
            pkg_rect = pygame.Rect(0, 0, pkg_size, pkg_size)
            pkg_rect.center = (body_rect.right - 2, body_rect.top + 2)
            pygame.draw.rect(surface, self.package_fill, pkg_rect, border_radius=3)
            pygame.draw.rect(surface, self.package_border, pkg_rect, width=1, border_radius=3)
            pygame.draw.line(
                surface,
                self.package_border,
                (pkg_rect.left + 2, pkg_rect.centery),
                (pkg_rect.right - 2, pkg_rect.centery),
                1,
            )

    def _draw_direction_indicator(
        self,
        surface: pygame.Surface,
        body_rect: pygame.Rect,
    ) -> None:
        """Draw a crisp directional triangle pointing in the robot's facing direction."""
        cx, cy = body_rect.center
        arrow_len = 6
        arrow_half = 4

        if self.direction == "RIGHT":
            tip = (body_rect.right + 4, cy)
            base_a = (body_rect.right - 2, cy - arrow_half)
            base_b = (body_rect.right - 2, cy + arrow_half)
        elif self.direction == "LEFT":
            tip = (body_rect.left - 4, cy)
            base_a = (body_rect.left + 2, cy - arrow_half)
            base_b = (body_rect.left + 2, cy + arrow_half)
        elif self.direction == "UP":
            tip = (cx, body_rect.top - 4)
            base_a = (cx - arrow_half, body_rect.top + 2)
            base_b = (cx + arrow_half, body_rect.top + 2)
        else:  # DOWN
            tip = (cx, body_rect.bottom + arrow_len - 2)
            base_a = (cx - arrow_half, body_rect.bottom - 2)
            base_b = (cx + arrow_half, body_rect.bottom - 2)

        pygame.draw.polygon(surface, self.indicator_color, [tip, base_a, base_b])
        pygame.draw.polygon(surface, self.border_color, [tip, base_a, base_b], width=1)
