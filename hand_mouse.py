# hand_mouse_low_latency_pinca_hold_tap_precision.py
# Latência baixa + PINÇA (tap/hold) + detecção mais precisa
# - Mão aberta => move (FAST_PATH)
# - Pinça polegar+indicador (tap) => clique esquerdo
# - Pinça polegar+indicador (hold >= PINCH_HOLD_TIME) => mouseDown (arrastar)
# - Pinça polegar+médio => **clique direito** (com histerese + cooldown)
# - Abanar mão p/ cima/baixo => scroll
# - Mão fechada por 5s => encerra
# + Detecção reforçada (modelo preciso, thresholds altos, reaquisição e melhoria de imagem)

import cv2
import numpy as np
import mediapipe as mp
import pyautogui
import time
from collections import deque
import math

# ===== Sistema =====
cv2.setUseOptimized(True)
pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0

# ===== Câmera/tela =====
CAM_W, CAM_H = 640, 360
AREA_MARGIN = 120
PREVIEW = False

# ===== Aperfeiçoamento de imagem =====
AUTO_ENHANCE = True
CLAHE_CLIP = 2.0
CLAHE_GRID = (8, 8)

# ===== Velocidade / latência =====
SPEED_GAIN   = 0.23
FAST_PATH    = True
MEDIAN_WIN   = 3
DEADZONE_PX  = 2

# ===== Pinça inteligente (indicador) =====
PINCH_DIST   = 38
PINCH_HYST   = 4
PINCH2       = PINCH_DIST * PINCH_DIST
PINCH_RELEASE2 = (PINCH_DIST + PINCH_HYST) ** 2

PINCH_HOLD_TIME   = 0.25
LEFT_CLICK_COOLDOWN = 0.16
_last_left_click_time  = 0.0

pinch_active   = False     # estado da pinça com indicador
pinch_dragging = False
pinch_start    = 0.0

# ===== Pinça com MÉDIO => **clique direito** =====
middle_pinch_active = False
RIGHT_CLICK_COOLDOWN = 0.20
_last_right_click_time = 0.0

# ===== Scroll por "abanar" =====
SCROLL_GAIN       = 1.2
SCROLL_COOLDOWN   = 0.04
HAND_MOVE_THRESH  = 10
_last_scroll = 0.0
_last_hand_y = None

# ===== Fechar: mão fechada por 5s =====
CLOSE_TIME_REQUIRED = 5.0
_close_start = None

# ===== MediaPipe (precisão ↑) =====
mp_hands = mp.solutions.hands

hands_main = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=1,
    model_complexity=1,
    min_detection_confidence=0.80,
    min_tracking_confidence=0.80
)

hands_reacq = mp_hands.Hands(
    static_image_mode=True,
    max_num_hands=1,
    model_complexity=1,
    min_detection_confidence=0.85,
    min_tracking_confidence=0.85
)

lost_frames = 0
LOST_TRIGGER = 2

# ===== Webcam =====
cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAM_W)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAM_H)
cap.set(cv2.CAP_PROP_FPS, 60)

# ===== Tela =====
screen_w, screen_h = pyautogui.size()

# ===== Estado de movimento =====
plocX, plocY = 0.0, 0.0
index_hist = deque(maxlen=MEDIAN_WIN)

# ===== Helpers =====
def clamp(v,a,b): return a if v<a else (b if v>b else v)
def up(tip,pip):   return tip[1] < pip[1]
def down(tip,pip): return tip[1] > pip[1]

def is_hand_closed(lm):
    return down(lm[8],lm[6]) and down(lm[12],lm[10]) and down(lm[16],lm[14]) and down(lm[20],lm[18])

def enhance_image_bgr(bgr):
    ycrcb = cv2.cvtColor(bgr, cv2.COLOR_BGR2YCrCb)
    y, cr, cb = cv2.split(ycrcb)
    clahe = cv2.createCLAHE(clipLimit=CLAHE_CLIP, tileGridSize=CLAHE_GRID)
    y2 = clahe.apply(y)
    ycrcb2 = cv2.merge([y2, cr, cb])
    return cv2.cvtColor(ycrcb2, cv2.COLOR_YCrCb2BGR)

def dist2(a,b):
    dx=a[0]-b[0]; dy=a[1]-b[1]
    return dx*dx + dy*dy

# ===== Loop =====
while True:
    ok, frame = cap.read()
    if not ok: break

    frame = cv2.flip(frame, 1)

    frame_proc = enhance_image_bgr(frame) if AUTO_ENHANCE else frame
    rgb = cv2.cvtColor(frame_proc, cv2.COLOR_BGR2RGB)
    rgb.flags.writeable = False

    result = hands_main.process(rgb)

    if not result.multi_hand_landmarks:
        lost_frames += 1
        if lost_frames >= LOST_TRIGGER:
            reacq = hands_reacq.process(rgb)
            if reacq.multi_hand_landmarks:
                result = reacq
                lost_frames = 0
    else:
        lost_frames = 0

    if result.multi_hand_landmarks:
        h,w,_ = frame.shape
        lm = result.multi_hand_landmarks[0].landmark
        lm_px = {i:(int(lm[i].x*w), int(lm[i].y*h)) for i in range(21)}

        tip_thumb  = lm_px[4]
        tip_index  = lm_px[8]
        tip_middle = lm_px[12]
        pip_index  = lm_px[6]
        palm       = lm_px[0]

        now = time.time()

        # ===== Encerrar: mão fechada por 5s =====
        if is_hand_closed(lm_px):
            if _close_start is None:
                _close_start = now
            elif now - _close_start >= CLOSE_TIME_REQUIRED:
                if pinch_dragging: pyautogui.mouseUp()
                break
        else:
            _close_start = None

        # ===== MOVIMENTO (mão aberta) =====
        hand_open = up(lm_px[8],lm_px[6]) and up(lm_px[12],lm_px[10]) and up(lm_px[16],lm_px[14]) and up(lm_px[20],lm_px[18])
        if hand_open:
            x1,y1 = AREA_MARGIN, AREA_MARGIN
            x2,y2 = w-AREA_MARGIN, h-AREA_MARGIN

            ix = clamp(tip_index[0], x1, x2)
            iy = clamp(tip_index[1], y1, y2)

            index_hist.append((ix,iy))
            mx = int(sorted(p[0] for p in index_hist)[len(index_hist)//2])
            my = int(sorted(p[1] for p in index_hist)[len(index_hist)//2])

            rel_x = (mx-x1)/(x2-x1)
            rel_y = (my-y1)/(y2-y1)
            tx = rel_x*screen_w
            ty = rel_y*screen_h

            if abs(tx - plocX) <= DEADZONE_PX and abs(ty - plocY) <= DEADZONE_PX:
                move_x, move_y = plocX, plocY
            else:
                if FAST_PATH:
                    move_x = plocX + (tx - plocX) * SPEED_GAIN
                    move_y = plocY + (ty - plocY) * SPEED_GAIN
                else:
                    move_x, move_y = tx, ty

            pyautogui.moveTo(int(move_x), int(move_y))
            plocX, plocY = move_x, move_y

        # ===== PINÇA inteligente (thumb + index) => tap/hold (clique ESQUERDO / arrastar) =====
        d_idx2 = dist2(tip_thumb, tip_index)

        if not pinch_active:
            if d_idx2 < PINCH2:
                pinch_active = True
                pinch_dragging = False
                pinch_start = now
        else:
            if d_idx2 < PINCH2:
                if not pinch_dragging and (now - pinch_start) >= PINCH_HOLD_TIME:
                    pyautogui.mouseDown()
                    pinch_dragging = True
            elif d_idx2 > PINCH_RELEASE2:
                if pinch_dragging:
                    pyautogui.mouseUp()
                else:
                    if (now - pinch_start) < PINCH_HOLD_TIME and (now - _last_left_click_time) > LEFT_CLICK_COOLDOWN:
                        pyautogui.click(button='left')
                        _last_left_click_time = now
                pinch_active = False
                pinch_dragging = False

        # ===== PINÇA (thumb + middle) => **clique DIREITO** =====
        d_mid2 = dist2(tip_thumb, tip_middle)
        if not middle_pinch_active:
            
            if d_mid2 < PINCH2 and (now - _last_right_click_time) > RIGHT_CLICK_COOLDOWN and not pinch_dragging:
                pyautogui.click(button='right')
                _last_right_click_time = now
                middle_pinch_active = True
        else:
            if d_mid2 > PINCH_RELEASE2:
                middle_pinch_active = False

        # ===== SCROLL: abanando a mão p/ cima/baixo =====
        if _last_hand_y is not None:
            dy = _last_hand_y - palm[1]   # mão subiu => dy>0
            if abs(dy) > HAND_MOVE_THRESH:
                nowt = time.perf_counter()
                if nowt - _last_scroll >= SCROLL_COOLDOWN:
                    pyautogui.scroll(int(dy * SCROLL_GAIN))
                    _last_scroll = nowt
        _last_hand_y = palm[1]

    else:
        # Sem mão: limpa estados
        if pinch_dragging:
            pyautogui.mouseUp()
        pinch_active = False
        pinch_dragging = False
        middle_pinch_active = False
        index_hist.clear()
        _last_hand_y = None

    if PREVIEW:
        h,w = frame.shape[:2]
        cv2.rectangle(frame,(AREA_MARGIN,AREA_MARGIN),(w-AREA_MARGIN,h-AREA_MARGIN),(60,60,60),1)
        cv2.imshow("Hand Mouse - Precise + Middle=Right Click", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

# ===== Fechamento =====
cap.release()
if PREVIEW:
    cv2.destroyAllWindows()
