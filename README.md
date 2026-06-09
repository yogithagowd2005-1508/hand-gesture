# 🎨 Virtual Painter

An AI-powered, real-time hand-gesture drawing application built with **Python**, **OpenCV**, and **MediaPipe**.

Draw in the air using only your index finger — no mouse, no stylus required.

---

## ✨ Features

| Feature | Details |
|---|---|
| ✋ Hand gesture recognition | MediaPipe Hands — 21-point skeleton tracking at 30–60 fps |
| 🎨 10 brush colors | Red, Orange, Yellow, Green, Cyan, Blue, Purple, Pink, White + Eraser |
| 📏 5 brush sizes | 4 / 8 / 14 / 22 / 32 px radius |
| 🧹 Eraser mode | Tap the "E" swatch or any eraser button |
| 💾 Save drawings | Canvas-only PNG or full-frame screenshot |
| 〰️ Smooth strokes | Moving-average interpolation removes jitter |
| 🖥️ Modern HUD | Semi-transparent toolbar, gesture badge, key hints |
| ⚡ FPS counter | Live frame-rate display (bottom-right) |
| 📸 Screenshot | Merged camera + painting saved to `screenshots/` |
| 🗂️ Clean structure | Single-responsibility modules in `utils/` |

---

## 📂 Project Structure

```
virtual_painter/
├── main.py                 # Entry point & app loop
├── requirements.txt
├── README.md
├── screenshots/            # Auto-created; saved PNGs land here
└── utils/
    ├── __init__.py
    ├── hand_detector.py    # MediaPipe hand tracking wrapper
    ├── gesture.py          # Gesture → action mapping
    ├── canvas.py           # Persistent drawing layer
    ├── brush.py            # Color / size / eraser state
    ├── interpolation.py    # Stroke smoothing
    └── ui_overlay.py       # HUD renderer
```

---

## 🚀 Quick Start

### 1. Clone

```bash
git clone https://github.com/your-username/virtual-painter.git
cd virtual-painter
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv .venv
# macOS / Linux
source .venv/bin/activate
# Windows
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

> **Python 3.10+** is required (uses `list[...]` type hints).

### 4. Run

```bash
python main.py
```

---

## 🎮 Controls

### Hand Gestures

| Gesture | Action |
|---|---|
| ☝️ Index finger up | **Draw** |
| ✌️ Index + middle up | **Hover / Select** toolbar items |
| ✋ All fingers up | Idle |
| ✊ Fist | Idle |

### Keyboard Shortcuts

| Key | Action |
|---|---|
| `Q` | Quit |
| `S` | Save canvas as PNG |
| `C` | Clear canvas |
| `P` | Save full screenshot (camera + painting) |
| `L` | Toggle MediaPipe landmark skeleton |

---

## ⚙️ Configuration

Edit the `CONFIG` dict at the top of `main.py`:

```python
CONFIG = {
    "camera_index": 0,          # webcam index (try 1 if default fails)
    "frame_width": 1280,
    "frame_height": 720,
    "flip_horizontal": True,    # mirror mode
    "detection_confidence": 0.75,
    "tracking_confidence": 0.75,
    "smoothing_factor": 5,      # higher = smoother but more lag
    "screenshot_dir": "screenshots",
    "show_landmarks": False,
}
```

---

## 🖼️ How It Works

```
Camera frame
    │
    ▼
MediaPipe Hands  ──►  21 landmarks (x, y)
    │
    ▼
GestureRecognizer  ──►  action: "draw" | "idle" | "none"
    │
    ├── UI hit-test  ──►  change color / size / clear / save
    │
    └── draw action  ──►  point added to buffer
                              │
                        Moving-average smooth
                              │
                        Canvas.draw_line()
                              │
                        Blend canvas over camera
                              │
                        UIOverlay.draw() HUD
                              │
                        cv2.imshow()
```

---

## 📦 Dependencies

| Package | Version | Purpose |
|---|---|---|
| `opencv-python` | ≥ 4.9 | Camera capture & rendering |
| `mediapipe` | ≥ 0.10 | Hand landmark detection |
| `numpy` | ≥ 1.26 | Array math & canvas buffer |

---

## 💡 Tips

- **Lighting matters** — make sure your hand is well-lit against a plain background for best tracking.
- If your webcam index is wrong, change `"camera_index": 1` (or 2) in `CONFIG`.
- Lower `detection_confidence` to `0.6` if detection is spotty; raise it to reduce false positives.
- Increase `smoothing_factor` to `8–10` for calligraphy-style smooth curves.

---

## 📜 License

MIT — free to use, modify, and distribute.
