"""Reading and writing the best score (previously duplicated in main.py and game_menu.py)."""
import config as cfg


def read_best_score() -> int:
    try:
        with open(cfg.BEST_SCORE_FILE, "r") as file:
            return int(file.read().strip())
    except (OSError, ValueError):
        return 0


def save_best_score(score: int) -> None:
    try:
        with open(cfg.BEST_SCORE_FILE, "w") as file:
            file.write(str(score))
    except OSError as error:
        print(f"Could not save best score: {error}")


def update_best_score(score: int) -> int:
    """Saves the score if it beats the stored best one and returns the best score."""
    best_score = read_best_score()
    if score > best_score:
        save_best_score(score)
        return score
    return best_score
