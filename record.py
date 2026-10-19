# -*- coding: utf-8 -*-
"""
record.py - Ghi lai cach anh choi Dark War (ban PC, full man hinh) de Claude quan sat.

Ghi gi:
  - Moi cu click / keo / cuon chuot: toa do (px vat ly), thoi diem, anh man hinh NGAY LUC bam
    va anh sau do 0.6s (ket qua), kem mieng cat 240x240 quanh diem bam.
  - Anh timeline moi 2s (thu nho 960x540).
  - Phim bam (ten phim, khong ghi noi dung chat).
Chi ghi khi cua so game dang o TRUOC (foreground). Chuyen sang app khac = tu dung ghi.

Phim dieu khien:
  F9  = danh dau moc ("bat dau viec X") - de anh chia doan cho de doc
  F10 = dung ghi
"""
import argparse, ctypes, json, os, sys, threading, time
from datetime import datetime

# DPI-aware -> toa do & anh theo pixel VAT LY (1920x1080), khong phai 1536x864 logic
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

import cv2
import mss
import numpy as np
import win32gui
import win32process
from pynput import keyboard, mouse

PATCH = 240          # canh mieng cat quanh diem bam
AFTER_DELAY = 0.6    # giay, chup anh "ket qua" sau click
TIMELINE_EVERY = 2.0 # giay
DRAG_PX = 12         # di chuyen > nguong nay = keo (drag)
JPG_Q = 85


def proc_exe(pid: int) -> str:
    k32 = ctypes.windll.kernel32
    h = k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return ""
    buf = ctypes.create_unicode_buffer(1024)
    size = ctypes.c_ulong(1024)
    ok = k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size))
    k32.CloseHandle(h)
    return buf.value if ok else ""


def foreground_info():
    hwnd = win32gui.GetForegroundWindow()
    if not hwnd:
        return "", ""
    title = win32gui.GetWindowText(hwnd)
    try:
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        exe = proc_exe(pid)
    except Exception:
        exe = ""
    return title, exe


def is_game(title: str, exe: str) -> bool:
    t = title.lower().replace(" ", "")
    e = os.path.basename(exe).lower()
    return ("darkwar" in t) or ("darkwar" in e)


class Recorder:
    def __init__(self, out_dir: str, any_window: bool = False):
        self.out = out_dir
        self.frames = os.path.join(out_dir, "frames")
        self.patches = os.path.join(out_dir, "patches")
        os.makedirs(self.frames, exist_ok=True)
        os.makedirs(self.patches, exist_ok=True)
        self.any_window = any_window
        self.t0 = time.time()
        self.lock = threading.Lock()
        self.ev = open(os.path.join(out_dir, "events.jsonl"), "a", encoding="utf-8")
        self.frame_id = 0
        self.stop = threading.Event()
        self.press = None       # (x, y, t, before_frame, patch, button)
        self.was_game = None
        self.marker = 0
        self.sct = None         # mss khong thread-safe -> khoa rieng
        self._sct_lock = threading.Lock()
        with mss.mss() as s:
            mon = s.monitors[1]
            self.mon = {k: mon[k] for k in ("left", "top", "width", "height")}
        meta = {
            "started": datetime.now().isoformat(timespec="seconds"),
            "monitor": self.mon,
            "patch": PATCH, "after_delay": AFTER_DELAY, "timeline_every": TIMELINE_EVERY,
        }
        with open(os.path.join(out_dir, "meta.json"), "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)

    # ---------- tien ich ----------
    def now(self) -> float:
        return round(time.time() - self.t0, 3)

    def log(self, **e):
        e.setdefault("t", self.now())
        with self.lock:
            self.ev.write(json.dumps(e, ensure_ascii=False) + "\n")
            self.ev.flush()

    def game_fg(self) -> bool:
        title, exe = foreground_info()
        ok = self.any_window or is_game(title, exe)
        if ok != self.was_game:
            self.was_game = ok
            self.log(type="focus", game=ok, title=title, exe=os.path.basename(exe))
            print(("  [ghi]  " if ok else "  [tam dung - khong phai game]  ") + title, flush=True)
        return ok

    def grab(self) -> np.ndarray:
        with self._sct_lock:
            if self.sct is None:
                self.sct = (getattr(mss, "MSS", None) or mss.mss)()
            img = np.asarray(self.sct.grab(self.mon))
        return np.ascontiguousarray(img[:, :, :3])  # BGRA -> BGR

    def save_frame(self, img: np.ndarray, tag: str, scale: float = 1.0) -> str:
        with self.lock:
            self.frame_id += 1
            fid = self.frame_id
        if scale != 1.0:
            img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        name = f"f{fid:05d}_{tag}.jpg"
        cv2.imwrite(os.path.join(self.frames, name), img, [cv2.IMWRITE_JPEG_QUALITY, JPG_Q])
        return name

    def save_patch(self, img: np.ndarray, x: int, y: int, name: str):
        h, w = img.shape[:2]
        r = PATCH // 2
        x0, y0 = max(0, x - r), max(0, y - r)
        x1, y1 = min(w, x + r), min(h, y + r)
        cv2.imwrite(os.path.join(self.patches, name), img[y0:y1, x0:x1],
                    [cv2.IMWRITE_JPEG_QUALITY, 92])

    # ---------- chuot ----------
    def on_click(self, x, y, button, pressed):
        if self.stop.is_set():
            return False
        if not self.game_fg():
            return
        x, y = int(x), int(y)
        btn = button.name if hasattr(button, "name") else str(button)
        if pressed:
            img = self.grab()
            before = self.save_frame(img, "before")
            pname = f"{before[:-4]}_p.jpg"
            self.save_patch(img, x, y, pname)
            self.press = (x, y, self.now(), before, pname, btn)
            return
        # release
        if not self.press:
            return
        px, py, pt, before, pname, pbtn = self.press
        self.press = None
        dist = ((x - px) ** 2 + (y - py) ** 2) ** 0.5
        hold = round(self.now() - pt, 3)
        kind = "drag" if dist > DRAG_PX else "click"
        ev = dict(type=kind, button=pbtn, x=px, y=py, t=pt, hold=hold,
                  before=before, patch=pname)
        if kind == "drag":
            ev.update(x2=x, y2=y, dist=round(dist, 1))
        self.log(**ev)
        print(f"  {kind:5s} {pbtn:5s} ({px},{py})" + (f" -> ({x},{y})" if kind == "drag" else "")
              + f"  hold={hold}s", flush=True)
        threading.Timer(AFTER_DELAY, self._after, args=(pt,)).start()

    def _after(self, t_click):
        if self.stop.is_set() or not self.game_fg():
            return
        name = self.save_frame(self.grab(), "after")
        self.log(type="after", of=t_click, frame=name)

    def on_scroll(self, x, y, dx, dy):
        if self.stop.is_set():
            return False
        if not self.game_fg():
            return
        self.log(type="scroll", x=int(x), y=int(y), dy=int(dy))

    # ---------- phim ----------
    def on_key(self, key):
        if key == keyboard.Key.f10:
            print("\n[F10] Dung ghi.", flush=True)
            self.stop.set()
            return False
        if key == keyboard.Key.f9:
            self.marker += 1
            self.log(type="marker", n=self.marker,
                     frame=self.save_frame(self.grab(), f"mark{self.marker}"))
            print(f"\n  === MOC #{self.marker} ===", flush=True)
            return
        if not self.game_fg():
            return
        name = getattr(key, "name", None) or getattr(key, "char", None) or str(key)
        self.log(type="key", key=name)

    # ---------- timeline ----------
    def timeline(self):
        last_tl = 0.0
        while not self.stop.is_set():
            time.sleep(0.25)
            if self.now() - last_tl >= TIMELINE_EVERY and self.game_fg():
                last_tl = self.now()
                name = self.save_frame(self.grab(), "tl", scale=0.5)
                self.log(type="tl", frame=name)

    def run(self, seconds: float = 0):
        print(f"Ghi vao: {self.out}")
        print(f"Man hinh: {self.mon['width']}x{self.mon['height']} (px vat ly)")
        print("Mo game len va choi binh thuong.  F9 = danh dau moc,  F10 = dung ghi.\n", flush=True)
        ml = mouse.Listener(on_click=self.on_click, on_scroll=self.on_scroll)
        kl = keyboard.Listener(on_press=self.on_key)
        ml.start(); kl.start()
        tl = threading.Thread(target=self.timeline, daemon=True); tl.start()
        try:
            while not self.stop.is_set():
                time.sleep(0.2)
                if seconds and self.now() >= seconds:
                    self.stop.set()
        except KeyboardInterrupt:
            self.stop.set()
        ml.stop(); kl.stop()
        self.ev.close()
        n_ev = sum(1 for _ in open(os.path.join(self.out, "events.jsonl"), encoding="utf-8"))
        print(f"\nXong. {self.frame_id} anh, {n_ev} su kien -> {self.out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None, help="thu muc ghi (mac dinh recordings/<ngay-gio>)")
    ap.add_argument("--seconds", type=float, default=0, help="tu dung sau N giay (0 = den khi bam F10)")
    ap.add_argument("--any-window", action="store_true", help="ghi ca khi khong phai game (de test)")
    a = ap.parse_args()
    here = os.path.dirname(os.path.abspath(__file__))
    out = a.out or os.path.join(here, "recordings", datetime.now().strftime("%Y-%m-%d_%H-%M-%S"))
    Recorder(out, any_window=a.any_window).run(a.seconds)
