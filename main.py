"""
Virtual Painter - AI-powered hand gesture drawing application
Uses MediaPipe for hand tracking and OpenCV for rendering
"""

import cv2
import numpy as np
import time
import os
from datetime import datetime

from utils.hand_detector import HandDetector
from utils.canvas import Canvas
from utils.ui_overlay import UIOverlay
from utils.brush import BrushManager
from utils.gesture import GestureRecognizer
from utils.interpolation import smooth_points


# ─────────────────────────────────────────────
#  Configuration
# ─────────────────────────────────────────────
CONFIG = {
    "camera_index": 0,
    "frame_width": 1280,        # preferred — actual may differ
    "frame_height": 720,
    "flip_horizontal": True,
    "detection_confidence": 0.75,
    "tracking_confidence": 0.75,
    "smoothing_factor": 5,
    "screenshot_dir": "screenshots",
    "show_landmarks": False,
}

# Palette: (B, G, R)
COLORS = {
    "Red":     (0,   0,   220),
    "Orange":  (0,   140, 255),
    "Yellow":  (0,   220, 255),
    "Green":   (0,   200, 80),
    "Cyan":    (220, 220, 0),
    "Blue":    (240, 100, 0),
    "Purple":  (200, 0,   180),
    "Pink":    (180, 60,  255),
    "White":   (255, 255, 255),
    "Eraser":  (0,   0,   0),
}

BRUSH_SIZES = [4, 8, 14, 22, 32]


# ─────────────────────────────────────────────
#  Main Application
# ─────────────────────────────────────────────
class VirtualPainter:
    def __init__(self):
        self.cap = self._init_camera()

        # ── Detect ACTUAL frame size delivered by the camera ──────────
        # cv2.CAP_PROP_FRAME_WIDTH/HEIGHT are *hints*; many cameras
        # ignore them or clamp to their native resolution.
        # We read a real frame so canvas & UI always match.
        self.frame_w, self.frame_h = self._read_actual_frame_size()
        print(f"[VirtualPainter] Camera resolution: {self.frame_w}×{self.frame_h}")

        self.detector = HandDetector(
            detection_confidence=CONFIG["detection_confidence"],
            tracking_confidence=CONFIG["tracking_confidence"],
        )
        # Canvas and UI are built to match the REAL frame dimensions
        self.canvas = Canvas(self.frame_w, self.frame_h)
        self.ui     = UIOverlay(self.frame_w, self.frame_h, COLORS, BRUSH_SIZES)
        self.brush  = BrushManager(list(COLORS.values())[0], BRUSH_SIZES[1])
        self.gesture = GestureRecognizer()

        self.prev_x, self.prev_y = None, None
        self.point_buffer = []
        self.drawing = False
        self.show_landmarks = CONFIG["show_landmarks"]

        self.fps_times: list[float] = []
        self.fps = 0

        os.makedirs(CONFIG["screenshot_dir"], exist_ok=True)

    # ── Camera ──────────────────────────────
    def _init_camera(self):
        cap = cv2.VideoCapture(CONFIG["camera_index"])
        cap.set(cv2.CAP_PROP_FRAME_WIDTH,  CONFIG["frame_width"])
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CONFIG["frame_height"])
        cap.set(cv2.CAP_PROP_FPS, 60)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        return cap

    def _read_actual_frame_size(self) -> tuple[int, int]:
        """
        Drain a few buffered frames and return the real (width, height)
        of whatever the camera actually delivers.
        """
        w = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        if w > 0 and h > 0:
            return w, h
        # Last resort: actually grab a frame
        for _ in range(3):
            ret, frame = self.cap.read()
            if ret and frame is not None:
                return frame.shape[1], frame.shape[0]
        return CONFIG["frame_width"], CONFIG["frame_height"]

    # ── FPS ─────────────────────────────────
    def _update_fps(self):
        now = time.time()
        self.fps_times.append(now)
        self.fps_times = [t for t in self.fps_times if now - t <= 1.0]
        self.fps = len(self.fps_times)

    # ── Screenshot ──────────────────────────
    def _save_screenshot(self, merged_frame):
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = os.path.join(CONFIG["screenshot_dir"], f"painting_{ts}.png")
        cv2.imwrite(path, merged_frame)
        print(f"[VirtualPainter] Screenshot saved → {path}")
        return path

    def _save_canvas(self):
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = os.path.join(CONFIG["screenshot_dir"], f"canvas_{ts}.png")
        cv2.imwrite(path, self.canvas.layer)
        print(f"[VirtualPainter] Canvas saved → {path}")
        return path

    # ── Drawing helpers ──────────────────────
    def _flush_buffer(self):
        if len(self.point_buffer) < 2:
            self.point_buffer.clear()
            return
        pts = smooth_points(self.point_buffer, window=CONFIG["smoothing_factor"])
        for i in range(1, len(pts)):
            x0, y0 = pts[i - 1]
            x1, y1 = pts[i]
            self.canvas.draw_line(
                x0, y0, x1, y1,
                color=self.brush.color,
                thickness=self.brush.size * 2,
                eraser=self.brush.is_eraser(),
            )
        self.point_buffer.clear()

    # ── Blend helpers ────────────────────────
    def _blend_frame(self, frame: np.ndarray) -> np.ndarray:
        """
        Merge camera frame with canvas layer.
        Resizes canvas to match frame if sizes differ
        (shouldn't happen after the fix, but kept as safety net).
        """
        canvas = self.canvas.layer

        fh, fw = frame.shape[:2]
        ch, cw = canvas.shape[:2]
        if (fw, fh) != (cw, ch):
            canvas = cv2.resize(canvas, (fw, fh), interpolation=cv2.INTER_LINEAR)

        mask = cv2.cvtColor(canvas, cv2.COLOR_BGR2GRAY)
        _, mask = cv2.threshold(mask, 10, 255, cv2.THRESH_BINARY)
        mask_inv = cv2.bitwise_not(mask)

        bg = cv2.bitwise_and(frame, frame, mask=mask_inv)
        fg = cv2.bitwise_and(canvas, canvas, mask=mask)
        return cv2.add(bg, fg)

    # ── Main loop ───────────────────────────
    def run(self):
        print("[VirtualPainter] Starting — press Q to quit, S to save canvas.")
        while True:
            ret, frame = self.cap.read()
            if not ret:
                print("[VirtualPainter] Camera read failed.")
                break

            if CONFIG["flip_horizontal"]:
                frame = cv2.flip(frame, 1)

            # If the camera delivers a different size mid-run, reinit canvas
            fh, fw = frame.shape[:2]
            if fw != self.frame_w or fh != self.frame_h:
                print(f"[VirtualPainter] Frame size changed to {fw}×{fh}, reinitialising.")
                self.frame_w, self.frame_h = fw, fh
                self.canvas = Canvas(fw, fh)
                self.ui     = UIOverlay(fw, fh, COLORS, BRUSH_SIZES)

            self._update_fps()

            frame, results = self.detector.find_hands(frame, draw=self.show_landmarks)
            landmarks = self.detector.get_landmarks(results, frame.shape)

            action = None
            finger_x, finger_y = None, None

            if landmarks:
                gesture_result = self.gesture.recognize(landmarks)
                action   = gesture_result["action"]
                finger_x = gesture_result["x"]
                finger_y = gesture_result["y"]

                ui_hit = self.ui.check_hit(finger_x, finger_y)

                if ui_hit:
                    kind, value = ui_hit
                    if kind == "color":
                        self.brush.set_color(value)
                        self.brush.set_eraser(value == COLORS["Eraser"])
                    elif kind == "size":
                        self.brush.set_size(value)
                    elif kind == "clear":
                        self.canvas.clear()
                    elif kind == "save":
                        self._save_canvas()
                    elif kind == "screenshot":
                        self._save_screenshot(self._blend_frame(frame))
                    self._flush_buffer()
                    self.prev_x, self.prev_y = None, None
                    self.drawing = False

                elif action == "draw":
                    self.point_buffer.append((finger_x, finger_y))
                    if len(self.point_buffer) >= CONFIG["smoothing_factor"]:
                        self._flush_buffer()
                    self.drawing = True
                    self.prev_x, self.prev_y = finger_x, finger_y

                else:
                    self._flush_buffer()
                    self.prev_x, self.prev_y = None, None
                    self.drawing = False

                if finger_x and finger_y:
                    color = (255, 255, 255) if self.brush.is_eraser() else self.brush.color
                    cv2.circle(frame, (finger_x, finger_y), self.brush.size, color, 2)
                    if self.brush.is_eraser():
                        cv2.circle(frame, (finger_x, finger_y), self.brush.size, (80, 80, 80), 1)

            else:
                self._flush_buffer()
                self.drawing = False

            output = self._blend_frame(frame)
            output = self.ui.draw(
                output,
                active_color=self.brush.color,
                active_size=self.brush.size,
                is_eraser=self.brush.is_eraser(),
                fps=self.fps,
                action=action,
            )

            cv2.imshow("Virtual Painter", output)

            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break
            elif key == ord("s"):
                self._save_canvas()
            elif key == ord("c"):
                self.canvas.clear()
            elif key == ord("l"):
                self.show_landmarks = not self.show_landmarks
            elif key == ord("p"):
                self._save_screenshot(self._blend_frame(frame))

        self.cap.release()
        cv2.destroyAllWindows()


# ─────────────────────────────────────────────
if __name__ == "__main__":
    painter = VirtualPainter()
    painter.run()
