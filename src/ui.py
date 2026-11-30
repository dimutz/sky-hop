"""Small UI helpers shared by the menu and the game over screen."""
import pygame

import config as cfg


class QuitGame(Exception):
    """Raised when the window is closed, so every screen can exit cleanly
    (camera released, pygame shut down) from a single place in main()."""


def poll_events():
    """Returns this frame's events and raises QuitGame if the window was closed."""
    events = pygame.event.get()
    if any(event.type == pygame.QUIT for event in events):
        raise QuitGame
    return events


def get_click(events):
    """Position of a left click that happened this frame, or None.

    Clicks are taken from MOUSEBUTTONDOWN events instead of
    pygame.mouse.get_pressed(), so a click triggers exactly once: holding the
    button no longer toggles Keys/Video every frame and a click on one screen
    no longer "falls through" to a button on the next screen.
    """
    for event in events:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            return event.pos
    return None


def draw_button(screen, font, text, rect, color, hover_color, click_pos=None, text_color=cfg.BLACK):
    """Draws a button (darker when hovered) and returns True if it was clicked."""
    hovered = rect.collidepoint(pygame.mouse.get_pos())
    pygame.draw.rect(screen, hover_color if hovered else color, rect)

    label = font.render(text, True, text_color)
    screen.blit(label, label.get_rect(center=rect.center))

    return click_pos is not None and rect.collidepoint(click_pos)
