
import cv2
import mediapipe as mp
import numpy as np
import random
mp_hands = mp.solutions.hands
hands_model = mp_hands.Hands(
    max_num_hands=1,
    min_detection_confidence=0.75,
    min_tracking_confidence=0.75
)

COLORS = [
    (0, 255, 255),   # Cyan
    (0, 255, 0),     # Green
    (255, 0, 255),   # Pink
    (0, 165, 255),   # Orange
    (255, 255, 0),   # Yellow
    (180, 0, 255),   # Purple
]
color_idx = 0
canvas       = None  
prev_draw    = None 
grab_start   = None  
canvas_offset = [0, 0] 


def fingers_up(lm):
    up = []
    up.append(lm[4].x < lm[3].x)          # thumb
    for tip, pip in [(8,6),(12,10),(16,14),(20,18)]:
        up.append(lm[tip].y < lm[pip].y)
    return up


def get_gesture(lm, w, h):
    up    = fingers_up(lm)
    count = sum(up)

    if count == 5:
        return "ERASE"
    if count == 0:
        return "FIST"
    if up[1] and not up[2] and not up[3] and not up[4]:
        return "DRAW"
    # pinch: thumb + index close together
    if up[0] and up[1] and not up[2] and not up[3] and not up[4]:
        tx, ty = lm[4].x * w, lm[4].y * h
        ix, iy = lm[8].x * w, lm[8].y * h
        if np.hypot(tx - ix, ty - iy) < 45:
            return "COLOR"
    return "IDLE"


def pen_line(layer, x1, y1, x2, y2, color):
    """Draw a clean thin neon line — outer soft glow + bright core."""
    # Soft outer glow
    glow = layer.copy()
    cv2.line(glow, (x1,y1), (x2,y2), color, 6)
    cv2.addWeighted(glow, 0.25, layer, 0.75, 0, layer)
    # Thin bright core
    cv2.line(layer, (x1,y1), (x2,y2), color, 2)
    # White hot center (1px)
    cv2.line(layer, (x1,y1), (x2,y2), (255,255,255), 1)

    # tiny sparkle dots occasionally
    if random.random() < 0.4:
        mx = (x1+x2)//2 + random.randint(-4,4)
        my = (y1+y2)//2 + random.randint(-4,4)
        cv2.circle(layer, (mx,my), random.randint(1,2), (255,255,255), -1)


def shift_canvas(layer, dx, dy):
    """Translate the entire canvas by (dx, dy)."""
    h, w = layer.shape[:2]
    M = np.float32([[1, 0, dx], [0, 1, dy]])
    return cv2.warpAffine(layer, M, (w, h))


def main():
    global canvas, color_idx, prev_draw, grab_start

    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 520)

    ret, frame = cap.read()
    frame = cv2.flip(frame, 1)
    h, w = frame.shape[:2]
    canvas = np.zeros((h, w, 3), dtype=np.uint8)

    color_cooldown = 0
    screenshot_n   = 0

    print("✨ Neon Pen running!")
    print("   ☝️  Index finger = Draw")
    print("   ✊  Fist         = Grab & move drawing")
    print("   🖐️  Open hand    = Erase")
    print("   👌  Pinch        = Change color")

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        frame = cv2.flip(frame, 1)
        h, w = frame.shape[:2]

        rgb     = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands_model.process(rgb)

        gesture = "IDLE"
        ix, iy  = None, None

        if results.multi_hand_landmarks:
            lm      = results.multi_hand_landmarks[0].landmark
            gesture = get_gesture(lm, w, h)

            # Index fingertip
            ix = int(lm[8].x * w)
            iy = int(lm[8].y * h)

            # Wrist as reference for grab
            wx_ = int(lm[0].x * w)
            wy_ = int(lm[0].y * h)

            if gesture == "DRAW":
                if prev_draw is not None:
                    pen_line(canvas, prev_draw[0], prev_draw[1], ix, iy, COLORS[color_idx])
                prev_draw  = (ix, iy)
                grab_start = None

            elif gesture == "FIST":
                if grab_start is not None:
                    dx = wx_ - grab_start[0]
                    dy = wy_ - grab_start[1]
                    if abs(dx) > 1 or abs(dy) > 1:          # avoid tiny jitter
                        canvas = shift_canvas(canvas, dx, dy)
                grab_start = (wx_, wy_)
                prev_draw  = None

            elif gesture == "ERASE":
                palm_x = int(lm[9].x * w)   # middle of palm
                palm_y = int(lm[9].y * h)
                cv2.circle(canvas, (palm_x, palm_y), 55, (0,0,0), -1)
                prev_draw  = None
                grab_start = None

            elif gesture == "COLOR" and color_cooldown == 0:
                color_idx      = (color_idx + 1) % len(COLORS)
                color_cooldown = 25
                prev_draw      = None
                grab_start     = None

            else:
                prev_draw  = None
                grab_start = None

        else:
            prev_draw  = None
            grab_start = None

        if color_cooldown > 0:
            color_cooldown -= 1

        dark_cam = (frame * 0.6).astype(np.uint8)

        # Add glow to canvas
        blurred  = cv2.GaussianBlur(canvas, (9, 9), 0)
        glowed   = cv2.addWeighted(canvas, 1.0, blurred, 0.5, 0)

        output = cv2.add(dark_cam, glowed)

        cv2.circle(output, (35, 35), 15, COLORS[color_idx], -1)
        cv2.circle(output, (35, 35), 17, (255,255,255), 1)

        labels = {
            "DRAW":  ("☝ DRAWING",  (0,255,100)),
            "FIST":  ("✊ MOVING",   (100,200,255)),
            "ERASE": ("🖐 ERASING",  (0,80,255)),
            "COLOR": ("👌 COLOR!",   (255,255,0)),
            "IDLE":  ("· · ·",       (80,80,80)),
        }
        txt, col = labels.get(gesture, ("", (200,200,200)))
        cv2.putText(output, txt, (60, 45), cv2.FONT_HERSHEY_SIMPLEX, 0.85, col, 2)

        # Cursor at fingertip when drawing
        if ix and iy and gesture == "DRAW":
            cv2.circle(output, (ix, iy), 5, COLORS[color_idx], -1)
            cv2.circle(output, (ix, iy), 7, (255,255,255), 1)

        cv2.putText(output, "Q: quit  |  S: save  |  C: clear",
                    (10, h-12), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (80,80,80), 1)

        cv2.imshow("✨ Neon Pen", output)

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('c'):
            canvas[:] = 0
        elif key == ord('s'):
            fname = f"drawing_{screenshot_n}.png"
            cv2.imwrite(fname, output)
            screenshot_n += 1
            print(f"📸 Saved {fname}")

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()