import random

import pygame

import config as cfg
from character import SPEED_X, jump_air_time, max_jump_height

PLATFORM_WIDTH = 60
PLATFORM_HEIGHT = 10
MIN_VERTICAL_SPACING = 60  # Minimum vertical distance between consecutive path platforms
# Maximum vertical distance between consecutive path platforms: a safety margin
# below the character's real jump height.
MAX_VERTICAL_SPACING = int(max_jump_height() * 0.75)
# Fraction of the horizontal distance the character can cover during a jump
# (with the arrow keys, the slower control) that platforms are allowed to use.
HORIZONTAL_REACH_MARGIN = 0.7
EXTRA_PLATFORM_CHANCE = 0.6  # Chance of an extra platform next to each path platform
MIN_GAP_BETWEEN_NEIGHBOURS = 40  # Horizontal gap between platforms at similar heights


# Platform class: Represents individual platforms in the game
class Platform:
    def __init__(self, x, y):
        self.image = pygame.Surface((PLATFORM_WIDTH, PLATFORM_HEIGHT))
        self.image.fill(cfg.BROWN)
        self.rect = self.image.get_rect(topleft=(x, y))
        self.is_jumped_on = False

    def draw(self, screen):
        screen.blit(self.image, self.rect)

    def jumped_on_platform(self):
        self.is_jumped_on = True

    def reset(self):
        self.is_jumped_on = False


def horizontal_reach(vertical_gap):
    """How far sideways (in px) a platform `vertical_gap` px higher can safely be."""
    return int(SPEED_X * jump_air_time(vertical_gap) * HORIZONTAL_REACH_MARGIN)


def _random_x_within_reach(target, vertical_gap, screen_width):
    reach = horizontal_reach(vertical_gap)
    min_x = max(0, target.rect.x - reach)
    max_x = min(screen_width - PLATFORM_WIDTH, target.rect.x + reach)
    return random.randint(min_x, max_x)


def _overlaps_neighbour(x, y, platforms):
    """True if a platform at (x, y) would touch or crowd one at a similar height."""
    return any(
        abs(y - p.rect.y) < MIN_VERTICAL_SPACING // 2 and
        abs(x - p.rect.x) < PLATFORM_WIDTH + MIN_GAP_BETWEEN_NEIGHBOURS
        for p in platforms
    )


def _add_next_step(platforms, previous, screen_width):
    """Adds the next path platform above `previous` (and maybe an extra one).

    Reachability is guaranteed from *every* platform:
    - the path platform is within jump range of the previous path platform;
    - an extra platform lies between the two path platforms in height and
      within jump range of the new path platform, so landing on it never
      leads to a dead end.
    The horizontal range comes from the real jump physics and covers most of
    the screen width, so platforms are spread out instead of forming a column.
    Returns the new path platform.
    """
    gap = random.randint(MIN_VERTICAL_SPACING, MAX_VERTICAL_SPACING)
    path_platform = Platform(_random_x_within_reach(previous, gap, screen_width), previous.rect.y - gap)
    platforms.append(path_platform)

    if random.random() < EXTRA_PLATFORM_CHANCE:
        for _ in range(20):
            y = random.randint(path_platform.rect.y + MIN_VERTICAL_SPACING // 3,
                               previous.rect.y - MIN_VERTICAL_SPACING // 2)
            x = _random_x_within_reach(path_platform, y - path_platform.rect.y, screen_width)
            if not _overlaps_neighbour(x, y, platforms):
                platforms.append(Platform(x, y))
                break

    return path_platform


def _fill_above(platforms, path_top, screen_width):
    """Continues the path until it goes past the top of the screen. Returns the new path top."""
    while path_top.rect.y > 0:
        path_top = _add_next_step(platforms, path_top, screen_width)
    return path_top


class PlatformGenerator:
    """Keeps the platforms of one game: removes those that left the screen and
    generates new ones above it, always continuing from the top of the path."""

    def __init__(self, screen_width, screen_height):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.path_top = None

    # Creates the initial platform (bottom center) and fills the screen above it
    def create_initial_platforms(self):
        x = self.screen_width // 2 - PLATFORM_WIDTH // 2
        y = self.screen_height - PLATFORM_HEIGHT - 100
        initial_platform = Platform(x, y)
        platforms = [initial_platform]
        self.path_top = _fill_above(platforms, initial_platform, self.screen_width)
        return initial_platform, platforms

    # Removes platforms that left the screen and continues the path above it
    def update(self, platforms):
        platforms = [platform for platform in platforms if platform.rect.top < self.screen_height]
        self.path_top = _fill_above(platforms, self.path_top, self.screen_width)
        return platforms
