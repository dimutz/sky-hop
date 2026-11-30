import os
import random

import pygame

import config as cfg
from character import Character
from game_menu import GameMenu
from game_platform import PlatformGenerator
from highscore import read_best_score, update_best_score
from reward import generate_rewards
from ui import QuitGame, draw_button, get_click, poll_events
from video_capture_processing import HandTracker

BUTTON_WIDTH, BUTTON_HEIGHT = 200, 50
SCROLL_SPEED = 1
REWARD_SPAWN_CHANCE = 0.005  # Per frame
REWARD_POINTS = 5
BACKGROUND_SWITCH_SCORE = 100  # The background alternates every 100 points
BLINK_INTERVAL_MS = 400


class Assets:
    """Images and fonts loaded once at startup.

    The game loop used to load and scale the background JPG from disk and
    create a new font on every single frame, which was expensive on its own.
    """

    def __init__(self):
        size = (cfg.WIDTH, cfg.HEIGHT)
        self.day_background = pygame.transform.scale(pygame.image.load(cfg.DAY_BACKGROUND).convert(), size)
        self.night_background = pygame.transform.scale(pygame.image.load(cfg.NIGHT_BACKGROUND).convert(), size)
        self.menu_font = pygame.font.Font(cfg.PIXEL_FONT, 35)
        self.hud_font = pygame.font.Font(cfg.ARCADE_FONT, 30)
        self.game_over_font = pygame.font.Font(cfg.PIXEL_FONT, 80)
        self.button_font = pygame.font.Font(cfg.PIXEL_FONT, 28)

    def background_for(self, score):
        if score % (2 * BACKGROUND_SWITCH_SCORE) < BACKGROUND_SWITCH_SCORE:
            return self.day_background
        return self.night_background


# Game over screen. Returns "restart", "back to menu" or "quit".
def game_over_screen(screen, clock, assets):
    button_x = cfg.WIDTH // 2 - BUTTON_WIDTH // 2
    buttons = [
        ("Restart", "restart", pygame.Rect(button_x, cfg.HEIGHT // 2, BUTTON_WIDTH, BUTTON_HEIGHT),
         cfg.GREEN, cfg.DARK_GREEN),
        ("Back to Menu", "back to menu", pygame.Rect(button_x, cfg.HEIGHT // 2 + 70, BUTTON_WIDTH, BUTTON_HEIGHT),
         cfg.BLUE, cfg.DARK_BLUE),
        ("Quit", "quit", pygame.Rect(button_x, cfg.HEIGHT // 2 + 140, BUTTON_WIDTH, BUTTON_HEIGHT),
         cfg.RED, cfg.DARK_RED),
    ]

    game_over_text = assets.game_over_font.render("GAME OVER", True, cfg.WHITE)
    game_over_rect = game_over_text.get_rect(center=(cfg.WIDTH // 2, cfg.HEIGHT // 3))

    while True:
        click = get_click(poll_events())

        screen.fill(cfg.BLACK)

        # Blinking "GAME OVER" text
        if (pygame.time.get_ticks() // BLINK_INTERVAL_MS) % 2 == 0:
            screen.blit(game_over_text, game_over_rect)

        chosen_action = None
        for label, action, rect, color, hover_color in buttons:
            if draw_button(screen, assets.button_font, label, rect, color, hover_color, click):
                chosen_action = action

        pygame.display.flip()
        # The shared clock is used; a new Clock() each frame never limited the
        # frame rate, so this screen ran at 100% CPU.
        clock.tick(cfg.FPS)

        if chosen_action:
            return chosen_action


def draw_hud(screen, assets, score, best_score):
    screen.blit(assets.hud_font.render(f"Score {score}", True, cfg.WHITE), (5, 20))
    screen.blit(assets.hud_font.render(f"Highscore {best_score}", True, cfg.WHITE), (5, 50))


# One round of the game. Returns the final score.
# With a tracker the character follows the index finger, otherwise the arrow keys.
def game_loop(screen, clock, assets, tracker=None):
    score = 0
    best_score = read_best_score()

    platform_generator = PlatformGenerator(cfg.WIDTH, cfg.HEIGHT)
    initial_platform, platforms = platform_generator.create_initial_platforms()

    character = Character(cfg.WIDTH, cfg.HEIGHT)
    character.y = initial_platform.rect.top - character.height

    rewards = []

    try:
        while True:
            poll_events()

            # Input: non-blocking in both modes
            if tracker is None:
                character.handle_movement(pygame.key.get_pressed())
            else:
                finger_x = tracker.latest_x
                if finger_x is not None:
                    character.handle_motion(finger_x)

            # Physics; a point for every new platform the character lands on
            landed_platform = character.update(platforms, cfg.HEIGHT, SCROLL_SPEED)
            if landed_platform is not None and not landed_platform.is_jumped_on:
                landed_platform.jumped_on_platform()
                score += 1

            if character.has_fallen(cfg.HEIGHT):
                return score

            platforms = platform_generator.update(platforms)

            # Rewards
            if random.random() < REWARD_SPAWN_CHANCE:
                generate_rewards(platforms, rewards, character)
            for reward in rewards:
                reward.update_position()
            collected = [reward for reward in rewards if reward.is_collected(character)]
            score += REWARD_POINTS * len(collected)
            rewards = [reward for reward in rewards
                       if reward not in collected and not reward.is_out_of_screen(cfg.HEIGHT)]

            # Drawing
            screen.blit(assets.background_for(score), (0, 0))
            for platform in platforms:
                platform.draw(screen)
            for reward in rewards:
                reward.draw(screen)
            character.draw(screen)
            draw_hud(screen, assets, score, max(score, best_score))

            pygame.display.flip()
            clock.tick(cfg.FPS)
    except QuitGame:
        # Keep the score if the window is closed in the middle of a game
        update_best_score(score)
        raise


def sync_hand_tracker(tracker, menu):
    """Starts or stops the camera so it matches the input mode chosen in the menu.

    The tracker is reused when restarting, so "Restart" does not reopen the camera.
    """
    if menu.use_video_input and tracker is None:
        tracker = HandTracker()
        if not tracker.start():
            print("Cannot open camera - switching to keyboard controls")
            menu.use_video_input = False
            return None
    elif not menu.use_video_input and tracker is not None:
        tracker.stop()
        return None
    return tracker


# Initializes the game and runs the menu -> game -> game over flow.
# A loop is used instead of the previous recursive calls (game_loop -> game_loop,
# game_loop -> main), which kept growing the call stack with every restart.
def main():
    # Centers the window on the screen
    os.environ['SDL_VIDEO_CENTERED'] = '1'

    pygame.init()
    screen = pygame.display.set_mode((cfg.WIDTH, cfg.HEIGHT))
    pygame.display.set_caption("Sky Hop")
    clock = pygame.time.Clock()

    assets = Assets()
    menu = GameMenu(screen, assets.menu_font, cfg.WIDTH, cfg.HEIGHT, clock)
    tracker = None

    try:
        action = "menu"
        while action != "quit":
            if action == "menu":
                action = menu.main_menu()
            elif action in ("start", "restart"):
                tracker = sync_hand_tracker(tracker, menu)
                score = game_loop(screen, clock, assets, tracker)
                update_best_score(score)
                action = game_over_screen(screen, clock, assets)
                if action == "back to menu":
                    # Release the camera while the player is in the menu
                    if tracker is not None:
                        tracker.stop()
                        tracker = None
                    action = "menu"
    except QuitGame:
        pass
    finally:
        if tracker is not None:
            tracker.stop()
        pygame.quit()


if __name__ == "__main__":
    main()
