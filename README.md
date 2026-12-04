<div align="center">

# AirInk

**Draw in the air with your finger. Hand tracking turns your webcam into a glowing neon canvas.**

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-5C3EE8?logo=opencv&logoColor=white)
![MediaPipe](https://img.shields.io/badge/MediaPipe-Hands-0097A7?logo=google&logoColor=white)

</div>

---

AirInk tracks 21 hand landmarks with MediaPipe, works out which fingers are raised, and maps that to
a gesture. Strokes are drawn with a soft outer glow, a bright core and small sparkles, then blended
over a dimmed camera feed for a neon look.

## Gestures

| Gesture | Action |
|---|---|
| ☝️ Index finger up | Draw |
| 👌 Thumb and index pinch | Next color (cyan, green, pink, orange, yellow, purple) |
| ✊ Fist | Grab the canvas and move it around |
| 🖐 Open palm | Erase around your palm |

| Key | Action |
|---|---|
| `S` | Save the drawing as an image |
| `C` | Clear the canvas |
| `Q` | Quit |

## Run it

```bash
pip install opencv-python mediapipe numpy
python neon.py
```

You need a webcam and good lighting.

## How it works

- **Finger state**: a fingertip is "up" when it is above its middle joint. For the thumb, its x position is compared instead.
- **Pinch**: the thumb and index fingertips are less than 45 px apart. A short cooldown stops the color from cycling repeatedly.
- **Grab**: while making a fist, the whole canvas layer is shifted with an affine transform that follows your hand.
- **Glow**: the canvas is blurred with a Gaussian blur, added back on top of itself, and layered over a darkened camera frame.
