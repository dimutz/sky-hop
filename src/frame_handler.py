import math

import cv2
import numpy as np
from mediapipe import solutions

INDEX_FINGER_TIP = 8  # Index tip landmark no. according to the MediaPipe documentation
MIN_LANDMARK_CONFIDENCE = 0.5

FONT_SIZE = 0.8
FONT_THICKNESS = 1
BLACK_COLOR = (0, 0, 0)
WHITE_COLOR = (255, 255, 255)
CYAN_COLOR = (0, 255, 240)


def get_index_fingertip(results):
    """Index fingertip landmark of the first detected hand, or None if it is
    missing, not visible enough, or outside the frame."""
    if not results.multi_hand_landmarks:
        return None

    # Only tracking 1 hand at a time
    landmark = results.multi_hand_landmarks[0].landmark[INDEX_FINGER_TIP]

    if ((landmark.HasField('visibility') and landmark.visibility < MIN_LANDMARK_CONFIDENCE) or
            (landmark.HasField('presence') and landmark.presence < MIN_LANDMARK_CONFIDENCE)):
        return None

    if not (0 < landmark.x < 1 and 0 < landmark.y < 1):
        return None

    return landmark


def get_index_fingertip_position(results):
    """Normalized x coordinate (0..1) of the index fingertip, or None."""
    landmark = get_index_fingertip(results)
    return None if landmark is None else landmark.x


def draw_landmarks_on_image(rgb_image: np.ndarray, results):
    annotated_image = np.copy(rgb_image)
    landmark = get_index_fingertip(results)
    if landmark is None:
        return annotated_image

    # Get pixel coordinates
    image_rows, image_cols, _ = rgb_image.shape
    x_px = min(math.floor(landmark.x * image_cols), image_cols - 1)
    y_px = min(math.floor(landmark.y * image_rows), image_rows - 1)
    landmark_px = (x_px, y_px)

    # Draw index tip landmark
    drawing_spec = solutions.drawing_utils.DrawingSpec(color=CYAN_COLOR)
    circle_border_radius = max(drawing_spec.circle_radius + 1, int(drawing_spec.circle_radius * 1.2))
    cv2.circle(annotated_image, landmark_px, circle_border_radius, WHITE_COLOR, drawing_spec.thickness)
    cv2.circle(annotated_image, landmark_px, drawing_spec.circle_radius,
               drawing_spec.color, drawing_spec.thickness)

    # Draw coordinates of index fingertip
    cv2.putText(annotated_image, f"x={landmark.x:.4f}", (0, image_rows // 2),
                cv2.FONT_HERSHEY_TRIPLEX, FONT_SIZE, BLACK_COLOR, FONT_THICKNESS, cv2.LINE_AA)
    return annotated_image
