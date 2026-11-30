import pygame

import config as cfg
from highscore import read_best_score
from ui import draw_button, get_click, poll_events

BUTTON_WIDTH, BUTTON_HEIGHT = 200, 50

INSTRUCTIONS = [
    "",
    "1. Use left or right arrow keys or",
    "move your index finger through camera capture!",
    "2. For the index finger movement capture,",
    "it doesn't matter what hand you use, just make sure",
    "you move your finger somewhere in the middle of",
    "the space captured by the camera!",
    "3. Avoid falling off the platforms!:)",
    "4. Collect special items to increase your score!",
    "",
    "Press B to go back to the menu",
]


class GameMenu:
    def __init__(self, screen, font, width, height, clock):
        self.screen = screen
        self.font = font
        self.width = width
        self.height = height
        self.clock = clock
        self.use_video_input = False

        # Fonts and images are loaded once here instead of on every frame
        self.title_font = pygame.font.Font(cfg.PIXEL_FONT, 100)
        self.highscore_font = pygame.font.Font(cfg.ARCADE_FONT, 30)
        self.instructions_font = pygame.font.Font(cfg.PIXEL_FONT, 20)

        # Stickers (only for design purposes)
        character_sticker = pygame.image.load(cfg.CHARACTER_IMAGE).convert_alpha()
        character_sticker = pygame.transform.scale(character_sticker, (105, 105))
        self.character_sticker = pygame.transform.rotate(character_sticker, 15)

        reward_sticker = pygame.image.load(cfg.REWARD_IMAGE).convert_alpha()
        reward_sticker = pygame.transform.scale(reward_sticker, (80, 80))
        self.reward_sticker_right = pygame.transform.rotate(reward_sticker, 300)
        self.reward_sticker_left = pygame.transform.rotate(reward_sticker, -10)

        # Menu buttons
        button_x = width // 2 - BUTTON_WIDTH // 2
        self.start_button = pygame.Rect(button_x, 220, BUTTON_WIDTH, BUTTON_HEIGHT)
        self.how_to_play_button = pygame.Rect(button_x, 300, BUTTON_WIDTH, BUTTON_HEIGHT)
        self.toggle_button = pygame.Rect(button_x, 380, BUTTON_WIDTH, BUTTON_HEIGHT)
        self.quit_button = pygame.Rect(button_x, 460, BUTTON_WIDTH, BUTTON_HEIGHT)

    # Draw text with different color margin (glowing effect)
    def draw_glowing_text(self, text, font, x, y, glow_color, text_color):
        text_surface = font.render(text, True, text_color)
        text_rect = text_surface.get_rect(center=(x, y))
        glow_surface = font.render(text, True, glow_color)

        # Layers of the glow color around the text, from the outside in
        for offset in range(5, 0, -1):
            for dx, dy in ((-offset, -offset), (offset, -offset), (-offset, offset), (offset, offset)):
                self.screen.blit(glow_surface, (text_rect.x + dx, text_rect.y + dy))

        self.screen.blit(text_surface, text_rect)

    # Draw rotated text with different color margin (glowing effect)
    def draw_rotated_text(self, text, x, y, angle, font, color, glow_color):
        text_rect = font.render(text, True, color).get_rect(topleft=(x, y))

        rotated_text = pygame.transform.rotate(font.render(text, True, color), angle)
        rotated_text_rect = rotated_text.get_rect(topright=text_rect.topright)

        rotated_glow = pygame.transform.rotate(font.render(text, True, glow_color), angle)
        glow_rect = rotated_glow.get_rect(topright=rotated_text_rect.topright)

        for offset in range(3, 0, -1):
            for dx, dy in ((-offset, -offset), (offset, -offset), (-offset, offset), (offset, offset)):
                self.screen.blit(rotated_glow, (glow_rect.x + dx, glow_rect.y + dy))

        self.screen.blit(rotated_text, rotated_text_rect.topleft)

    def toggle_video_input(self):
        self.use_video_input = not self.use_video_input

    # "How to play" screen, where the players can see the game instructions
    def how_to_play(self):
        title_surface = self.font.render("How to play Sky Hop:", True, cfg.BLACK)
        title_rect = title_surface.get_rect(center=(self.width // 2, 100))
        lines = [self.instructions_font.render(line, True, cfg.BLACK) for line in INSTRUCTIONS]

        while True:
            for event in poll_events():
                if event.type == pygame.KEYDOWN and event.key in (pygame.K_b, pygame.K_ESCAPE):
                    return

            self.screen.fill(cfg.PASTEL_GREEN)
            self.screen.blit(title_surface, title_rect)

            self.screen.blit(self.reward_sticker_right, self.reward_sticker_right.get_rect(
                bottomright=(self.width - 40, self.height - 40)))
            self.screen.blit(self.reward_sticker_left, self.reward_sticker_left.get_rect(
                bottomleft=(self.width // 2 - 250, self.height - 45)))

            # Draws each line on the screen and centers it
            for i, line_surface in enumerate(lines):
                self.screen.blit(line_surface, line_surface.get_rect(center=(self.width // 2, 150 + i * 30)))

            pygame.display.update()
            self.clock.tick(cfg.FPS)

    # Main menu. Returns "start" or "quit".
    def main_menu(self):
        # High score displayed with 6 figures, completed with 0s
        formatted_highscore = str(read_best_score()).zfill(6)

        while True:
            click = get_click(poll_events())

            self.screen.fill(cfg.PASTEL_GREEN)
            self.draw_glowing_text("Sky Hop", self.title_font, self.width // 2, 120, cfg.DUSTY_ROSE, cfg.WHITE)

            self.draw_rotated_text("High Score", self.width // 2 + 120, 25, -20,
                                   self.highscore_font, cfg.WHITE, cfg.HUNTER_GREEN)
            self.draw_rotated_text(formatted_highscore, self.width // 2 + 140, 55, -20,
                                   self.highscore_font, cfg.WHITE, cfg.HUNTER_GREEN)

            self.screen.blit(self.character_sticker,
                             self.character_sticker.get_rect(center=(self.width // 2 - 220, 180)))
            self.screen.blit(self.reward_sticker_right, self.reward_sticker_right.get_rect(
                bottomright=(self.width - 40, self.height - 20)))

            start = draw_button(self.screen, self.font, "Start Game", self.start_button,
                                cfg.LIGHT_PINK, cfg.PINK, click)
            how_to_play = draw_button(self.screen, self.font, "How to play", self.how_to_play_button,
                                      cfg.LIGHT_PINK, cfg.PINK, click)
            toggle = draw_button(self.screen, self.font, "Video" if self.use_video_input else "Keys",
                                 self.toggle_button, cfg.LIGHT_PINK, cfg.PINK, click)
            quit_game = draw_button(self.screen, self.font, "Quit", self.quit_button,
                                    cfg.LIGHT_PINK, cfg.PINK, click)

            pygame.display.update()
            self.clock.tick(cfg.FPS)

            if start:
                return "start"
            if how_to_play:
                self.how_to_play()
            if toggle:
                self.toggle_video_input()
            if quit_game:
                return "quit"
