"""Camera capture and hand tracking.

The game loop must never wait for the camera. Previously, every game frame
called cap.read() (which blocks until the webcam delivers the next frame,
~33 ms at 30 fps) and then ran MediaPipe on it (another 20-60 ms on a CPU),
so the whole game was throttled to roughly 10-15 fps and felt heavy.

HandTracker moves all of that onto a background thread. The thread keeps only
the most recent fingertip position; the game loop just reads that value, which
is instant. Both OpenCV's capture and MediaPipe's inference run in native code
that releases the GIL, so a regular thread is enough here (no multiprocessing
needed).
"""
import threading
import time

import cv2
import mediapipe as mp

from frame_handler import draw_landmarks_on_image, get_index_fingertip_position

CAMERA_INDEX = 0
# Hand detection does not need HD frames: smaller frames are captured and
# processed much faster.
FRAME_WIDTH = 320
FRAME_HEIGHT = 240
# A position older than this is ignored (e.g. the hand left the frame).
STALE_POSITION_SECONDS = 0.5


def create_hand_detector():
    return mp.solutions.hands.Hands(
        max_num_hands=1,
        model_complexity=0,  # Lighter, faster model; enough for one fingertip
        min_detection_confidence=0.5,
        min_tracking_confidence=0.5,
    )


def open_camera(camera_index=CAMERA_INDEX, width=FRAME_WIDTH, height=FRAME_HEIGHT):
    """Opens the webcam, or returns None if it is not available."""
    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        cap.release()
        return None
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    # Keep the driver from queueing old frames (not supported by every backend)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    return cap


def read_rgb_frame(cap):
    """Reads one mirrored RGB frame, or returns None if the read failed."""
    ret, frame = cap.read()
    # The frame must be checked before using it (flip() used to crash on None)
    if not ret or frame is None:
        return None
    frame = cv2.flip(frame, 1)
    return cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)


class HandTracker:
    """Tracks the index fingertip on a background thread.

    Usage:
        tracker = HandTracker()
        if tracker.start():
            ...
            x = tracker.latest_x   # normalized 0..1, or None
            ...
            tracker.stop()
    """

    def __init__(self, camera_factory=open_camera, detector_factory=create_hand_detector):
        self._camera_factory = camera_factory
        self._detector_factory = detector_factory
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread = None
        self._latest_x = None
        self._latest_time = 0.0

    def start(self) -> bool:
        """Opens the camera and starts tracking. Returns False if the camera is unavailable."""
        if self.is_running:
            return True

        cap = self._camera_factory()
        if cap is None:
            return False

        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, args=(cap,), name="HandTracker", daemon=True)
        self._thread.start()
        return True

    def stop(self):
        """Stops tracking and releases the camera."""
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=2)
            self._thread = None
        with self._lock:
            self._latest_x = None

    @property
    def is_running(self):
        return self._thread is not None and self._thread.is_alive()

    @property
    def latest_x(self):
        """Most recent normalized x of the index fingertip, or None if there is no recent one."""
        with self._lock:
            if self._latest_x is None:
                return None
            if time.monotonic() - self._latest_time > STALE_POSITION_SECONDS:
                return None
            return self._latest_x

    def _run(self, cap):
        detector = None
        try:
            # The detector is created and used only on this thread
            detector = self._detector_factory()
            while not self._stop_event.is_set():
                rgb_frame = read_rgb_frame(cap)
                if rgb_frame is None:
                    time.sleep(0.01)  # Avoid a busy loop if the camera hiccups
                    continue

                rgb_frame.flags.writeable = False  # Lets MediaPipe avoid a copy
                results = detector.process(rgb_frame)
                x = get_index_fingertip_position(results)

                if x is not None:
                    with self._lock:
                        self._latest_x = x
                        self._latest_time = time.monotonic()
        except Exception as error:  # Never let the tracker crash silently
            print(f"Hand tracking stopped: {error}")
        finally:
            if detector is not None:
                detector.close()
            cap.release()


def capture_video_demo():
    """Standalone preview of the hand tracking (press q to quit)."""
    cap = open_camera()
    if cap is None:
        print("Cannot open camera")
        return

    with create_hand_detector() as detector:
        while True:
            rgb_frame = read_rgb_frame(cap)
            if rgb_frame is None:
                print("Can't receive frame. Exiting ...")
                break

            results = detector.process(rgb_frame)
            processed_frame = draw_landmarks_on_image(rgb_frame, results)
            cv2.imshow("Test Hand Landmark", cv2.cvtColor(processed_frame, cv2.COLOR_RGB2BGR))
            if cv2.waitKey(1) == ord('q'):
                break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == '__main__':
    capture_video_demo()
