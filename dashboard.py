import cv2
import numpy as np
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk
from datetime import datetime
import serial, time

# ==== Serial Setup (Pico on USB) ====
try:
    ser = serial.Serial('COM4', 115200, timeout=1)  # change COM port if needed
    time.sleep(2)  # wait for Pico reset
    print("[INFO] Connected to Pico on COM4")
except Exception as e:
    print("[ERROR] Could not open serial port:", e)
    ser = None

# ==== Arm Control ====
def move_arm(color):
    if not ser:
        print(f"[FALLBACK] Would move for {color}")
        return

    if color in ["Red", "Blue", "White"]:
        # Step 1: pickup
        ser.write(b"PICKUP\n")
        time.sleep(3)  # wait while Pico finishes pickup

        # Step 2: drop based on color
        ser.write((color.upper() + "\n").encode())
        print(f"[SEND] PICKUP → {color}")

def stop_arm():
    if ser:
        ser.write(b"STOP\n")
        print("[SEND] STOP")


# ==== Color Detection ====
def detect_color(frame):
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    # HSV ranges
    lower_red1, upper_red1 = np.array([0, 100, 100]),  np.array([10, 255, 255])
    lower_red2, upper_red2 = np.array([160, 100, 100]), np.array([179, 255, 255])
    lower_blue, upper_blue = np.array([100, 150, 50]),  np.array([140, 255, 255])
    lower_white, upper_white = np.array([0, 0, 200]),   np.array([180, 55, 255])

    masks = {
        "Red":   cv2.inRange(hsv, lower_red1, upper_red1) | cv2.inRange(hsv, lower_red2, upper_red2),
        "Blue":  cv2.inRange(hsv, lower_blue, upper_blue),
        "White": cv2.inRange(hsv, lower_white, upper_white),
    }

    detected, max_area, best_box = "Unknown", 0, None
    for color, mask in masks.items():
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area > 500:  # ignore noise
                x, y, w, h = cv2.boundingRect(cnt)
                if area > max_area:
                    max_area, detected, best_box = area, color, (x, y, w, h)

    if best_box:
        x, y, w, h = best_box
        color_map = {"Red": (0, 0, 255), "Blue": (255, 0, 0), "White": (255, 255, 255)}
        box_color = color_map.get(detected, (255, 255, 0))
        cv2.rectangle(frame, (x, y), (x + w, y + h), box_color, 2)
        cv2.putText(frame, detected, (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, box_color, 2)

    return detected, frame


# ==== UI App ====
class App:
    def __init__(self):
        self.window = tk.Tk()
        self.window.title("Colour Detection & Robot Arm Dashboard")
        self.window.geometry("960x720")
        self.window.configure(bg="#111423")
        self.window.protocol("WM_DELETE_WINDOW", self.on_close)

        # ttk Style
        style = ttk.Style()
        style.theme_use("default")
        style.configure(".", font=("Segoe UI", 11))
        style.configure("TButton", padding=10, relief="flat", foreground="white", background="#2b2f4a")
        style.map("TButton", background=[("active", "#3a3f6b")], relief=[("pressed", "flat")])
        style.configure("Primary.TButton", background="#5b8cff")
        style.map("Primary.TButton", background=[("active", "#7aa2ff")])
        style.configure("Danger.TButton", background="#ff5b6e")
        style.map("Danger.TButton", background=[("active", "#ff7b8b")])
        style.configure("Info.TButton", background="#02b39b")
        style.map("Info.TButton", background=[("active", "#12c8b0")])

        # Title
        tk.Label(self.window, text="Robot Arm Colour Detection",
                 font=("Segoe UI Semibold", 22), bg="#111423", fg="white").pack(pady=(16, 6))

        # Button bar
        bar = tk.Frame(self.window, bg="#111423")
        bar.pack(pady=(0, 12))

        self.btn_start = ttk.Button(bar, text="▶ Start Scan", style="Primary.TButton", command=self.start_scan)
        self.btn_stop  = ttk.Button(bar, text="■ Cancel",     style="Danger.TButton",  command=self.stop_scan)
        self.btn_log   = ttk.Button(bar, text="🗒 View Log",  style="Info.TButton",    command=self.show_log)
        self.btn_start.grid(row=0, column=0, padx=6)
        self.btn_stop.grid(row=0, column=1, padx=6)
        self.btn_log.grid(row=0, column=2, padx=6)

        # Video area
        self.video_label = tk.Label(self.window, bg="#111423")
        self.video_label.pack()

        # Info rows
        self.color_text = tk.StringVar(value="Detected Color: None")
        tk.Label(self.window, textvariable=self.color_text, font=("Segoe UI", 16),
                 fg="#6ee7ff", bg="#111423").pack(pady=(12, 4))

        self.status = tk.StringVar(value="Robot Arm Status: Idle")
        tk.Label(self.window, textvariable=self.status, font=("Segoe UI", 13),
                 fg="#f2d675", bg="#111423").pack()

        # Camera
        self.cap = cv2.VideoCapture(0)

        # State
        self.scanning = False
        self.last_detected = None
        self.log = []

        # Start UI loop
        self.update_frame()

    # ----- Controls -----
    def start_scan(self):
        self.scanning = True
        self.set_status("Scanning…")

    def stop_scan(self):
        self.scanning = False
        self.last_detected = None
        stop_arm()
        self.set_status("Scan cancelled")

    def set_status(self, msg, reset_after_ms=3000):
        self.status.set(msg)
        self.window.after(reset_after_ms, lambda: self.status.set("Robot Arm Status: Idle"))

    # ----- Logging -----
    def add_log(self, color):
        ts = datetime.now().strftime("%H:%M:%S")
        self.log.append((ts, color))

    def show_log(self):
        top = tk.Toplevel(self.window)
        top.title("Detection Log")
        top.geometry("420x380")
        top.configure(bg="#0f1322")

        ttk.Label(top, text="Detected Colours", font=("Segoe UI Semibold", 14)).pack(pady=(10, 6))

        tree = ttk.Treeview(top, columns=("time", "color"), show="headings", height=12)
        tree.heading("time", text="Time")
        tree.heading("color", text="Color")
        tree.column("time", width=100, anchor="center")
        tree.column("color", width=280, anchor="center")
        tree.pack(padx=12, pady=6, fill="both", expand=True)

        for ts, color in self.log:
            tree.insert("", "end", values=(ts, color))

        footer = tk.Frame(top, bg="#0f1322")
        footer.pack(pady=8)
        ttk.Button(footer, text="Clear Log", style="Danger.TButton",
                   command=lambda: (self.log.clear(), [tree.delete(i) for i in tree.get_children()])
                   ).pack()

    # ----- Video / Detection Loop -----
    def update_frame(self):
        ret, frame = self.cap.read()
        if ret:
            detected = "Unknown"
            if self.scanning:
                detected, frame = detect_color(frame)
                self.color_text.set(f"Detected Color: {detected}")

                # Move only when new colour is observed
                if detected in ["Red", "Blue", "White"] and detected != self.last_detected:
                    move_arm(detected)
                    self.set_status(f"Robot Arm moved for {detected}")
                    self.add_log(detected)
                    self.last_detected = detected
            else:
                self.color_text.set("Detected Color: (scanning paused)")

            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            imgtk = ImageTk.PhotoImage(image=Image.fromarray(frame_rgb))
            self.video_label.imgtk = imgtk
            self.video_label.configure(image=imgtk)

        self.window.after(30, self.update_frame)

    def on_close(self):
        try:
            self.cap.release()
            cv2.destroyAllWindows()
        finally:
            stop_arm()
        self.window.destroy()


if __name__ == "__main__":
    App().window.mainloop()
