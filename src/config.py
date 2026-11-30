"""Shared constants: window size, frame rate, colors and asset paths."""
from pathlib import Path

# Assets are resolved relative to this file, so the game works no matter
# which directory it is launched from (previously it only worked from src/).
ASSETS_DIR = Path(__file__).resolve().parent / "features"


def asset(name: str) -> str:
    return str(ASSETS_DIR / name)


WIDTH, HEIGHT = 600, 600
FPS = 60

# Asset files
CHARACTER_IMAGE = asset("final_character.png")
REWARD_IMAGE = asset("final_reward.png")
DAY_BACKGROUND = asset("first_background.jpg")
NIGHT_BACKGROUND = asset("second_background.jpg")
PIXEL_FONT = asset("PixelOperator-Bold.ttf")
ARCADE_FONT = asset("ARCADECLASSIC.TTF")
BEST_SCORE_FILE = asset("best_score.txt")

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (255, 123, 108)
DARK_RED = (234, 60, 83)
GREEN = (152, 251, 152)
DARK_GREEN = (76, 154, 42)
BLUE = (82, 178, 191)
DARK_BLUE = (40, 80, 194)
PASTEL_GREEN = (107, 125, 125)
LIGHT_PINK = (234, 212, 252)
PINK = (236, 130, 236)
DUSTY_ROSE = (134, 84, 103)
HUNTER_GREEN = (53, 94, 59)
BROWN = (139, 69, 19)
