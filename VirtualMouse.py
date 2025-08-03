import cv2
import numpy as np
import time
import autopy
import mediapipe as mp
import threading
import tkinter as tk
from PIL import Image, ImageTk
import sys
import os

# Cek jika platform Windows
try:
    import win32api
    import win32process
    WIN32_AVAILABLE = True
except ImportError:
    WIN32_AVAILABLE = False

def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)
# Konfigurasi awal
wCam, hCam = 640, 480
ui_width, ui_height = 320, 240
frameR = 70
smoothening = 3
scale_factor = 1.5
click_delay = 0.4
depth_threshold = 0.1

pTime = 0
plocX, plocY = 0, 0
clocX, clocY = 0, 0
last_left_click_time = 0
last_right_click_time = 0
last_double_click_time = 0
# Inisialisasi MediaPipe
mp_drawing = mp.solutions.drawing_utils
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7)
wScr, hScr = autopy.screen.size()

def set_thread_priority():
    if not WIN32_AVAILABLE:
        return
    try:
        THREAD_ALL_ACCESS = 0x1F03FF
        pid = win32api.GetCurrentThreadId()
        handle = win32api.OpenThread(THREAD_ALL_ACCESS, False, pid)
        win32process.SetThreadPriority(handle, win32process.THREAD_PRIORITY_HIGHEST)
    except Exception:
        pass

def detect_click(dist, threshold, last_time, action_fn, color, img, coord):
    current_time = time.time()
    if dist < threshold and current_time - last_time[0] > click_delay:
        action_fn()
        cv2.circle(img, coord, 12, color, cv2.FILLED)
        last_time[0] = current_time


def start_mouse_control():
    global pTime, plocX, plocY, clocX, clocY, last_left_click_time, last_right_click_time, last_double_click_time

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        return

    cap.set(3, wCam)
    cap.set(4, hCam)

    cv2.namedWindow("Camera View", cv2.WINDOW_NORMAL)
    cv2.setWindowProperty("Camera View", cv2.WND_PROP_TOPMOST, 1)
    cv2.resizeWindow("Camera View", ui_width, ui_height)

    set_thread_priority()

    while True:
        success, img = cap.read()
        if not success:
            time.sleep(0.01)
            continue

        imgRGB = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        results = hands.process(imgRGB)

        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                mp_drawing.draw_landmarks(img, hand_landmarks, mp_hands.HAND_CONNECTIONS)

                index_finger = hand_landmarks.landmark[8]
                thumb = hand_landmarks.landmark[4]
                ring = hand_landmarks.landmark[16]
                middle = hand_landmarks.landmark[12]

                hand_depth = index_finger.z

                x_index, y_index = int(index_finger.x * wCam), int(index_finger.y * hCam)
                x_thumb, y_thumb = int(thumb.x * wCam), int(thumb.y * hCam)
                x_middle, y_middle = int(middle.x * wCam), int(middle.y * hCam)
                x_ring, y_ring = int(ring.x * wCam), int(ring.y * hCam)

                movement_threshold = 100

                if 10 < x_index < (wCam - 10) and 10 < y_index < (hCam - 10):
                    if index_finger.y < hand_landmarks.landmark[6].y:
                        x3 = np.interp(x_index, (frameR, wCam - frameR), (0, wScr * scale_factor))
                        y3 = np.interp(y_index, (frameR, hCam - frameR), (0, hScr * scale_factor))

                        x3 = min(max(x3, 0), wScr - 2)
                        y3 = min(max(y3, 0), hScr - 1)

                        clocX = plocX + (x3 - plocX) / smoothening
                        clocY = plocY + (y3 - plocY) / smoothening

                        mouse_x = int(max(0, min(wScr - 1, wScr - clocX)))
                        mouse_y = int(max(0, min(hScr - 1, clocY)))

                        current_mouse_pos = (mouse_x, mouse_y)

                        if 'prev_mouse_pos' not in globals():
                            prev_mouse_pos = None

                        if prev_mouse_pos is None or (
                            abs(mouse_x - prev_mouse_pos[0]) > movement_threshold or 
                            abs(mouse_y - prev_mouse_pos[1]) > movement_threshold
                        ):
                            autopy.mouse.move(mouse_x, mouse_y)

                        prev_mouse_pos = current_mouse_pos

                        plocX, plocY = clocX, clocY
                        cv2.circle(img, (x_index, y_index), 10, (255, 0, 255), cv2.FILLED)

                if abs(hand_depth) < depth_threshold:
                    dist_right_click = np.linalg.norm(np.array([x_index, y_index]) - np.array([x_thumb, y_thumb]))
                    dist_left_click = np.linalg.norm(np.array([x_index, y_index]) - np.array([x_middle, y_middle]))
                    dist_double_click = np.linalg.norm(np.array([x_thumb, y_thumb]) - np.array([x_ring, y_ring]))

                    # Klik kanan
                    detect_click(dist_right_click, 30, [last_right_click_time],
                                lambda: autopy.mouse.click(autopy.mouse.Button.RIGHT),
                                (0, 0, 255), img, (x_index, y_index))

                    # Klik satu kali
                    detect_click(dist_left_click, 30, [last_left_click_time],
                                lambda: autopy.mouse.click(),
                                (0, 255, 0), img, (x_index, y_index))

                    # Klik dua kali
                    detect_click(dist_double_click, 30, [last_double_click_time],
                                lambda: [autopy.mouse.click(), autopy.mouse.click()],
                                (255, 255, 0), img, (x_ring, y_ring))

        cTime = time.time()
        fps = 1 / (cTime - pTime + 1e-6)
        pTime = cTime
        cv2.putText(img, f'FPS: {int(fps)}', (10, 40), cv2.FONT_HERSHEY_PLAIN, 2, (0, 255, 0), 2)
        resized_img = cv2.resize(img, (ui_width, ui_height))
        cv2.imshow("Camera View", resized_img)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

def start_detection_thread():
    detection_thread = threading.Thread(target=start_mouse_control)
    detection_thread.daemon = True
    detection_thread.start()

def create_main_menu():
    root = tk.Tk()
    root.title("Virtual Mouse")
    root.geometry("400x350")
    root.configure(bg="#007bff")

    try:
        cursor_img = Image.open(resource_path("cursor_icon.png"))
        cursor_img = cursor_img.resize((80, 80), Image.LANCZOS)
        cursor_photo = ImageTk.PhotoImage(cursor_img)
        img_label = tk.Label(root, image=cursor_photo, bg="#d0eaff")
        img_label.image = cursor_photo
        img_label.pack(pady=10)
    except Exception:
        pass

    title_label = tk.Label(root, text="MOUSE", font=("Helvetica", 40, "bold"), fg="white", bg="#007bff")
    title_label.pack()

    orientation_label = tk.Label(root, text="Virtual Orientation", font=("Helvetica", 18, "bold"), fg="white", bg="#007bff")
    orientation_label.pack(pady=5)

    start_button = tk.Button(root, text="Start Detection", width=15, height=1, bg="#ff9900", fg="white",
                             activebackground="#cc7a00", command=start_detection_thread, relief=tk.RIDGE, bd=5)
    start_button.pack(pady=10)

    exit_button = tk.Button(root, text="Exit", width=15, height=1, bg="#ff9900", fg="white",
                             activebackground="#cc7a00", command=root.quit, relief=tk.RIDGE, bd=5)
    exit_button.pack(pady=10)

    root.mainloop()

if __name__ == "__main__":
    create_main_menu()
