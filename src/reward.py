import pygame

import config as cfg

REWARD_SIZE = (35, 35)

_reward_image = None


def _get_reward_image():
    # The image is loaded from disk once and shared by all rewards
    # (previously every reward re-read and re-scaled the PNG).
    global _reward_image
    if _reward_image is None:
        image = pygame.image.load(cfg.REWARD_IMAGE).convert_alpha()
        _reward_image = pygame.transform.smoothscale(image, REWARD_SIZE)
    return _reward_image


class Reward:
    """A collectible that sits centered on top of a platform and moves with it."""

    def __init__(self, platform):
        self.image = _get_reward_image()
        self.width, self.height = self.image.get_size()
        self.platform = platform
        self.update_position()

    def update_position(self):
        self.x = self.platform.rect.x + (self.platform.rect.width // 2) - (self.width // 2)
        self.y = self.platform.rect.y - self.height

    def is_collected(self, character):
        return (
            self.x < character.x + character.width and
            self.x + self.width > character.x and
            self.y < character.y + character.height and
            self.y + self.height > character.y
        )

    def is_out_of_screen(self, screen_height):
        return self.y + self.height >= screen_height

    def draw(self, screen):
        screen.blit(self.image, (self.x, self.y))


def generate_rewards(platforms, rewards, character, min_distance=200):
    """Adds rewards on platforms above the character, keeping them apart from each other."""
    for platform in platforms:
        candidate = Reward(platform)

        # Skip platforms below the character
        if candidate.y > character.y + character.height:
            continue

        # Keep a minimum distance between rewards
        if any(abs(r.x - candidate.x) < min_distance and abs(r.y - candidate.y) < min_distance
               for r in rewards):
            continue

        rewards.append(candidate)

    return rewards
