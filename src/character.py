import pygame

import config as cfg

CHARACTER_SIZE = (80, 80)
GRAVITY = 0.15
JUMP_FORCE = -8
MAX_FALL_SPEED = 5
SPEED_X = 5  # Horizontal speed with the arrow keys
MAX_MOTION_SPEED = 10  # Maximum horizontal speed with hand tracking
MOTION_EASING = 0.25  # Fraction of the distance to the finger covered each frame
LANDING_TOLERANCE = 10  # How far below a platform's top the character can still land on it


def max_jump_height():
    """Height (in pixels) of a full jump, computed with the same physics as update()."""
    velocity, height = JUMP_FORCE, 0
    while velocity < 0:
        height -= velocity
        velocity = min(velocity + GRAVITY, MAX_FALL_SPEED)
    return height


def jump_air_time(rise):
    """Frames from the start of a jump until the character comes back down
    to `rise` pixels above the starting point (same physics as update())."""
    velocity, height, frames = JUMP_FORCE, 0, 0
    while True:
        height -= velocity
        velocity = min(velocity + GRAVITY, MAX_FALL_SPEED)
        frames += 1
        if velocity > 0 and height <= rise:
            return frames


class Character:
    def __init__(self, screen_width, screen_height):
        # Load the character image and smoothly scale it to the desired dimensions
        image = pygame.image.load(cfg.CHARACTER_IMAGE).convert_alpha()
        self.image = pygame.transform.smoothscale(image, CHARACTER_SIZE)
        self.width, self.height = self.image.get_size()

        # Starting position of the character (at the bottom center)
        self.x = (screen_width // 2) - (self.width // 2)
        self.y = screen_height - self.height - 10

        self.velocity_y = 0
        self.screen_width = screen_width

    def _clamp_to_screen(self):
        # Prevent the character from moving outside the screen's boundaries
        self.x = max(0, min(self.x, self.screen_width - self.width))

    def handle_movement(self, keys):
        if keys[pygame.K_LEFT]:
            self.x -= SPEED_X
        if keys[pygame.K_RIGHT]:
            self.x += SPEED_X
        self._clamp_to_screen()

    def handle_motion(self, norm_x):
        """Moves the character's center towards the normalized finger position.

        The step is proportional to the distance (with a maximum speed), so the
        character no longer jitters back and forth around the target as it did
        with a fixed 5px step.
        """
        target_center = norm_x * self.screen_width
        distance = target_center - (self.x + self.width / 2)
        step = max(-MAX_MOTION_SPEED, min(MAX_MOTION_SPEED, distance * MOTION_EASING))
        self.x += step
        self._clamp_to_screen()

    def find_landing_platform(self, platforms):
        """Returns the platform the character is landing on while falling, or None."""
        if self.velocity_y <= 0:
            return None
        bottom = self.y + self.height
        for platform in platforms:
            if (self.x + self.width > platform.rect.left and
                    self.x < platform.rect.right and
                    platform.rect.top <= bottom <= platform.rect.top + LANDING_TOLERANCE):
                return platform
        return None

    def update(self, platforms, screen_height, scroll_speed):
        """Applies physics and scrolling. Returns the platform landed on this frame, or None."""
        landed_platform = self.find_landing_platform(platforms)
        if landed_platform is not None:
            # Align the character on top of the platform and jump again
            self.y = landed_platform.rect.top - self.height
            self.velocity_y = JUMP_FORCE
        else:
            self.y += self.velocity_y
            self.velocity_y = min(self.velocity_y + GRAVITY, MAX_FALL_SPEED)

        # If the character moves past a value, an automatic scroll downward is made
        if self.y < screen_height // 4:
            # Whole pixels: pygame.Rect truncates floats differently for negative
            # (above the screen) and positive coordinates, which used to slowly
            # change the distances between platforms.
            scroll = int(abs(self.velocity_y) + scroll_speed)
            for platform in platforms:
                platform.rect.y += scroll
            self.y = screen_height // 4

        return landed_platform

    def has_fallen(self, screen_height):
        return self.y + self.height >= screen_height

    def draw(self, screen):
        screen.blit(self.image, (self.x, self.y))
