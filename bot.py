# -*- coding: utf-8 -*-
"""
bot.py - Auto tap ket Zombie Xac Uop Khong Lo cho Dark War (ban PC, full man hinh 1920x1080).

Vong lap:  kinh lup -> Zombie Xac Uop Khong Lo -> Tim -> Tap Ket -> Hanh Quan -> cho doi ve.
Bot NHIN man hinh (khop mau nut trong templates/) roi moi bam, khong bam mu.

Chay:   python bot.py                 (cho 140s moi vong, khong gioi han so lan)
        python bot.py --cycle 100 --max 7
Dung:   F10 (bat ky luc nao).  Bot tu TAM DUNG khi cua so game khong o truoc (anh Alt-Tab ra ngoai).
"""
import argparse, ctypes, os, re, sys, threading, time
from datetime import datetime

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass

import cv2
import mss
import numpy as np
import win32con
import win32gui
from pynput import keyboard, mouse
from pynput.keyboard import Key

try:
    import winocr            # OCR co san cua Windows - doc so the luc
except Exception:
    winocr = None

HERE = os.path.dirname(os.path.abspath(__file__))
STAMINA_ROI = (1790, 6, 1912, 52)   # o so the luc (tia set) goc tren phai, chi hien khi bang Tap Ket mo
STAMINA_MAX = 200
STAMINA_COST = 15
TPL_DIR = os.path.join(HERE, "templates")

# ten mau : (vung tim x0,y0,x1,y1  |  nguong khop)
TARGETS = {
    "search":    ((0, 830, 90, 920), 0.85),
    # UI moi them Zombie Xac Uop, doi icon va day nut Tim sang mep phai.
    # Khop than Xac Uop bang anh xam, nhan duoc ca luc chua chon; bo goc vang ra khoi mau.
    "mummytab":  ((75, 700, 750, 860), 0.85),
    "tim":       ((1000, 970, 1920, 1060), 0.85),
    "tapket":    ((840, 580, 1090, 710), 0.80),
    "hanhquan":  ((1480, 700, 1800, 870), 0.85),
    # linh/tuong chua ve: 5 o tuong trong, nut Hanh Quan XAM (khong bam duoc) -> dong bang, cho roi thu lai
    "hanhquan_grey": ((1480, 700, 1800, 870), 0.85),
    # Icon trang thai tren avatar 1. Khong do mau vong: cong trinh/map phia sau co the xanh/cam.
    "team_rally":  ((1840, 478, 1875, 513), 0.82),
    "team_march":  ((1840, 478, 1875, 513), 0.75),
    "team_attack": ((1840, 478, 1875, 513), 0.82),
    "team_return": ((1840, 478, 1875, 513), 0.82),
    # het the luc: nut Hanh Quan doi thanh "Bo Sung The Luc" (cung cho) -> bang "Nhan Them"
    "refill":    ((1480, 700, 1800, 870), 0.85),
    "nhanthem":  ((860, 176, 1060, 224), 0.80),   # tieu de bang Nhan Them
    "x20":       ((900, 460, 1045, 530), 0.80),   # nut chon so luong (hang "10 The Luc", KHONG phai hang Mua KC)
    "dung":      ((1030, 455, 1180, 535), 0.85),  # nut Dung (dung vat pham, khong ton kim cuong)
    "closex":    ((1130, 170, 1200, 230), 0.80),  # nut X dong bang
    # Hop "Goi y" (Thoat tro choi? / Muc tieu dang bi tap ket, tiep tuc?) : LUON bam Huy, KHONG BAO GIO bam Xac nhan
    "goiy":      ((860, 395, 1060, 455), 0.75),   # tieu de "Goi y" - bat moi hop xac nhan kieu nay (hop Thoat chi 0.79)
    "thoat":     ((850, 500, 1070, 565), 0.85),
    "huy":       ((740, 620, 980, 710), 0.85),
    # man toan trang (Thu, ...) co nut mui ten quay lai goc duoi trai
    "back":      ((0, 975, 320, 1070), 0.80),   # goc trai (Thu, huan luyen) hoac x~227 (man Chat); map chi 0.47
    # chua tri linh bi thuong: nut "+" xanh canh kinh lup -> bang Chua Tri Thuong Binh
    # -> Chua Tri (goc phai duoi bang) -> doi thanh Ho Tro Lien Minh -> bam. Nut GIUA "Hoan thanh ngay 85" = KIM CUONG, cam.
    # O CANH KINH LUP (93,870) dung chung: qua (mac dinh) / "+" (can chua) / nam tay bang, ong tiem (dang chua)
    # / CHAN DUNG LINH (chua xong -> PHAI BAM NHAN, neu khong che mat "+") / muc tieu do (HUD don trai khi qua vang)
    "heal_plus":     ((50, 830, 140, 910), 0.80),
    "heal_busy":     ((50, 830, 140, 910), 0.80),   # icon dang chua tri (thay cho +)
    "heal_syringe":  ((50, 830, 140, 910), 0.80),   # ong tiem 1% = CUNG LA nut chua tri (user xac nhan 13/09)
    "slot_gift":     ((50, 830, 140, 910), 0.80),
    "slot_target":   ((50, 830, 140, 910), 0.80),
    "collect_warrior": ((50, 830, 140, 910), 0.80), # chan dung linh chua xong -> bam nhan
    "collect_warrior_red": ((50, 830, 140, 910), 0.80), # bien the chan dung mu do
    "collect_blue_helmet": ((50, 830, 140, 910), 0.80), # chan dung mu xanh xam
    "collect_cav":     ((50, 830, 140, 910), 0.80),
    "collect_archer":  ((50, 830, 140, 910), 0.80),
    "chuatri_title": ((120, 240, 400, 300), 0.80),
    "chuatri":       ((300, 745, 455, 800), 0.80),  # chi nhan "Chua Tri", phan gio ben duoi thay doi
    "hotro":         ((300, 745, 455, 825), 0.80),
    # CHAM SOC ACC: bang trai (tab o mep trai) -> hang nao "Da hoan thanh" co nut TICK XANH thay cho mui ten
    # -> bam tick -> Noi Tru An, menu trai linh -> Huan Luyen (icon mu) -> man huan luyen -> nut Huan Luyen -> Tang Toc hien
    # -> mui ten quay lai -> The Gioi. KHONG bao gio bam "Hoan thanh ngay" (kim cuong, nut cam ben trai).
    "panel_open":     ((0, 255, 170, 310), 0.80),     # tab "Noi Tru An" sang = bang trai dang mo
    "done_check":     ((255, 450, 305, 740), 0.80),   # tick xanh o cot nut (hang linh y~480/531/583, nghien cuu ~660/712)
    "huanluyen_menu": ((600, 450, 1400, 760), 0.80),  # icon Huan Luyen tren menu trai (vi tri theo trai)
    "huanluyen_btn":  ((960, 890, 1200, 970), 0.80),  # nhan "Huan Luyen" tren nut xanh (bo phan gio)
    "tangtoc":        ((960, 890, 1200, 970), 0.80),  # "Tang Toc" = dang huan luyen
    "thegioi":        ((1800, 980, 1920, 1080), 0.80),# nut The Gioi (o Noi Tru An) de ve map
    # NHAN RUONG QUA: map -> nut "Noi Tru An" (goc duoi phai) -> bong bong RUONG tren noc Kho -> bam -> ve The Gioi
    "noitruan":       ((1800, 980, 1920, 1080), 0.80),
    "chest":          ((40, 40, 1880, 1000), 0.75),   # bong bong rương tren Kho (cat tu anh user 1917px -> live chi ~0.8)
    "chest2":         ((40, 40, 1880, 1000), 0.75),   # bong bong rương tren Tham Hiem Doanh Trai (cat tu anh LIVE)
    # bam ruong Tham Hiem -> man "Tham Hiem" + bang "Thuong Tham Hiem" -> nut NHAN (chi sang khi toi gio) -> X -> mui ten -> base
    # bam ruong KHO -> overlay co gai om ruong + "Thoi gian con lai den lan thu thap vat tu tiep theo" -> bam ra ngoai de dong
    "kho_reward":     ((700, 860, 1220, 900), 0.80),
    "thamhiem_title": ((800, 255, 1120, 310), 0.80),
    "nhan_btn":       ((840, 720, 1080, 810), 0.85),
    "closex_th":      ((1120, 255, 1190, 310), 0.80),
}
PANEL_TAB = (10, 460)           # mep trai map: mo bang; khi bang mo, tay cam o (320, 460)
TAB_DOT_ROI = (0, 400, 60, 520) # CHAM DO goc tren phai tab = co hang da hoan thanh (135 px do khi co, 0 khi khong)
CARE_ROWS = [(480, "Dung Si", "troop"), (531, "Xa Thu", "troop"), (583, "Ky Binh", "troop"),
             (660, "Nghien cuu 1", "research"), (712, "Nghien cuu 2", "research"),
             (352, "Xay dung 1", "build"), (403, "Xay dung 2", "build")]
STAMINA_BAR_ROI = (828, 286, 1172, 316)   # chu "N/200" trong bang Nhan Them
THAMHIEM_BAR_ROI = (760, 366, 1160, 375)  # thanh "Thoi gian Tham Hiem" (bang Thuong Tham Hiem): xanh = da tich, toi = con lai
X20_LABEL_ROI = (928, 476, 1030, 516)     # nhan tren nut chon so luong
TEAM_STATUS_TEMPLATES = ("team_rally", "team_march", "team_attack", "team_return")


# ---------- chuot bang SendInput (su kien that: game Unity can thay chuot DI CHUYEN roi moi nhan) ----------
_user32 = ctypes.windll.user32
_ULONG_PTR = ctypes.c_size_t


class _MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", ctypes.c_long), ("dy", ctypes.c_long), ("mouseData", ctypes.c_ulong),
                ("dwFlags", ctypes.c_ulong), ("time", ctypes.c_ulong), ("dwExtraInfo", _ULONG_PTR)]


class _INPUTU(ctypes.Union):
    _fields_ = [("mi", _MOUSEINPUT)]


class _INPUT(ctypes.Structure):
    _fields_ = [("type", ctypes.c_ulong), ("u", _INPUTU)]


def _send_mouse(flags: int, dx: int = 0, dy: int = 0):
    inp = _INPUT()
    inp.type = 0
    inp.u.mi = _MOUSEINPUT(dx, dy, 0, flags, 0, 0)
    _user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(_INPUT))


def mouse_move_abs(x: int, y: int):
    sw, sh = _user32.GetSystemMetrics(0), _user32.GetSystemMetrics(1)   # DPI-aware -> px vat ly
    _send_mouse(0x0001 | 0x8000, int(x * 65535 / (sw - 1)), int(y * 65535 / (sh - 1)))


def mouse_wheel(ticks: int, x: int = 960, y: int = 540):
    """Lan chuot tai (x,y): ticks < 0 = lan xuong (zoom OUT trong base)."""
    mouse_move_abs(x, y); time.sleep(0.15)
    for _ in range(abs(ticks)):
        inp = _INPUT(); inp.type = 0
        inp.u.mi = _MOUSEINPUT(0, 0, (120 if ticks > 0 else -120) & 0xFFFFFFFF, 0x0800, 0, 0)   # MOUSEEVENTF_WHEEL
        _user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(_INPUT)); time.sleep(0.12)


def mouse_drag_abs(x0: int, y0: int, x1: int, y1: int, steps: int = 12):
    """Keo chuot (pan base/map) tu (x0,y0) den (x1,y1)."""
    mouse_move_abs(x0, y0); time.sleep(0.1)
    _send_mouse(0x0002); time.sleep(0.12)
    for i in range(1, steps + 1):
        mouse_move_abs(int(x0 + (x1 - x0) * i / steps), int(y0 + (y1 - y0) * i / steps)); time.sleep(0.03)
    time.sleep(0.15); _send_mouse(0x0004)


def mouse_click_abs(x: int, y: int):
    mouse_move_abs(x, y); time.sleep(0.05)
    mouse_move_abs(x + 1, y + 1); time.sleep(0.04)     # nhich nhe de game cap nhat vi tri con tro
    mouse_move_abs(x, y); time.sleep(0.10)
    _send_mouse(0x0002); time.sleep(0.09)               # LEFTDOWN
    _send_mouse(0x0004)                                 # LEFTUP


class Bot:
    def __init__(self, cycle: float, max_rallies: int, retry_wait: float, max_fails: int,
                 min_stamina: int = STAMINA_COST, regen_wait_min: float = 20, stop_low: bool = False,
                 auto_refill: bool = True, max_refills: int = 10, auto_heal: bool = True,
                 troops_wait: float = 30, busy_wait: float = 15, min_wait: float = 30, care_every: float = 0,
                 no_rally: bool = False, auto_care: bool = True, chest_every: float = 1800,
                 thamhiem_hours: float = 0):
        self.thamhiem_hours = thamhiem_hours
        self.cycle, self.max, self.retry_wait, self.max_fails = cycle, max_rallies, retry_wait, max_fails
        self.min_stamina, self.regen_wait_min, self.stop_low = min_stamina, regen_wait_min, stop_low
        self.auto_refill, self.max_refills, self.refills = auto_refill, max_refills, 0
        self.auto_heal = auto_heal
        self.troops_wait = troops_wait
        self.busy_wait, self.busy = busy_wait, 0
        self.min_wait = min_wait
        self.care_every, self.last_care, self.cared = care_every, time.time(), 0
        self.auto_care, self.care_skip_until = auto_care, 0.0
        self.collected, self.last_slot_shot = 0, 0.0
        self.chest_every, self.last_chest, self.chests = chest_every, 0.0, 0
        self.no_rally = no_rally
        self.stamina = None          # so the luc doc duoc lan gan nhat (None = chua biet)
        self.stop = threading.Event()
        self.mouse = mouse.Controller()
        self.kb = keyboard.Controller()
        self.sct = (getattr(mss, "MSS", None) or mss.mss)()
        self.mon = self.sct.monitors[1]
        self.tpl = {}
        for n in TARGETS:
            p = os.path.join(TPL_DIR, f"{n}.png")
            t = cv2.imread(p, cv2.IMREAD_GRAYSCALE)
            if t is None:
                sys.exit(f"Thieu mau {p}")
            self.tpl[n] = t
        self.logdir = os.path.join(HERE, "bot_logs", datetime.now().strftime("%Y-%m-%d_%H-%M-%S"))
        os.makedirs(self.logdir, exist_ok=True)
        self.logf = open(os.path.join(self.logdir, "log.txt"), "a", encoding="utf-8")
        self.count = 0
        self.fails = 0
        self.paused_msg = False

    # ---------- log ----------
    def log(self, msg: str):
        line = f"[{datetime.now().strftime('%H:%M:%S')}] {msg}"
        print(line, flush=True)
        self.logf.write(line + "\n"); self.logf.flush()

    def shot(self, tag: str) -> np.ndarray:
        img = self.grab()
        name = f"{datetime.now().strftime('%H%M%S')}_{tag}.jpg"
        cv2.imwrite(os.path.join(self.logdir, name), img, [cv2.IMWRITE_JPEG_QUALITY, 80])
        return img

    # ---------- man hinh ----------
    def grab(self) -> np.ndarray:
        img = np.asarray(self.sct.grab(self.mon))
        return np.ascontiguousarray(img[:, :, :3])

    def find(self, name: str, img=None):
        """-> (score, cx, cy) toa do tam nut tren man hinh; score < nguong = khong thay."""
        (x0, y0, x1, y1), thr = TARGETS[name]
        if img is None:
            img = self.grab()
        g = cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY)
        r = cv2.matchTemplate(g, self.tpl[name], cv2.TM_CCOEFF_NORMED)
        _, score, _, loc = cv2.minMaxLoc(r)
        th, tw = self.tpl[name].shape
        return score, x0 + loc[0] + tw // 2, y0 + loc[1] + th // 2

    def visible(self, name: str, img=None) -> bool:
        s, _, _ = self.find(name, img)
        return s >= TARGETS[name][1]

    def mummy_selected(self, img=None) -> bool:
        """Ca 4 goc vang phai bao quanh DUNG hinh Zombie Xac Uop, khong phai quai ben canh."""
        if img is None:
            img = self.grab()
        s, cx, cy = self.find("mummytab", img)
        if s < TARGETS["mummytab"][1]:
            return False
        # Toa do tuong doi so voi tam mau than quai: the quai co the doi cot.
        for dx, dy in ((-58, -48), (41, -48), (-58, 62), (41, 62)):
            x, y = cx + dx, cy + dy
            if x < 0 or y < 0 or x + 23 > img.shape[1] or y + 23 > img.shape[0]:
                return False
            hsv = cv2.cvtColor(img[y:y + 23, x:x + 23], cv2.COLOR_BGR2HSV)
            gold = cv2.inRange(hsv, (14, 120, 150), (40, 255, 255))
            if np.count_nonzero(gold) / gold.size < 0.20:
                return False
        return True

    def select_mummy(self) -> bool:
        """Chon dung quai va doi khung vang xac nhan; khong Tim quai cu neu nhan dien hong."""
        for attempt in range(3):
            if self.stop.is_set():
                return False
            img = self.grab()
            if self.mummy_selected(img):
                return True
            s, x, y = self.find("mummytab", img)
            if s < TARGETS["mummytab"][1]:
                self.log("khong thay Zombie Xac Uop Khong Lo; chon tab Tap Ket trong bang tim quai")
                return False
            self.click(x, y + 58, "chon Zombie Xac Uop Khong Lo")  # nhan duoi hinh, chuot khong che mau
            # Cu bam dau sau Alt-Tab co the bi game nuot; doi va thu lai toi da 3 lan.
            until = time.time() + 2
            while time.time() < until and not self.stop.is_set():
                if self.mummy_selected():
                    return True
                time.sleep(0.2)
        self.log("chua thay khung vang quanh Zombie Xac Uop Khong Lo -> khong bam Tim")
        return False

    def ocr(self, roi, pattern: str, img=None):
        """OCR Windows tren 1 vung: phong x6, thu ca anh dao mau; tra ve match cua `pattern` hoac None."""
        if winocr is None:
            return None
        if img is None:
            img = self.grab()
        x0, y0, x1, y1 = roi
        g = cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY)
        g = cv2.resize(g, None, fx=6, fy=6, interpolation=cv2.INTER_CUBIC)
        for v in (g, 255 - g):
            try:
                txt = winocr.recognize_cv2_sync(cv2.cvtColor(v, cv2.COLOR_GRAY2BGR), "en").get("text", "") or ""
            except Exception as e:
                self.log(f"OCR loi: {e}"); return None
            m = re.search(pattern, txt.replace(" ", ""))
            if m:
                return m
        return None

    def read_stamina(self, tries: int = 3):
        """So the luc o goc tren phai (chi hien khi bang Tap Ket mo). -> int hoac None."""
        for i in range(tries):
            m = self.ocr(STAMINA_ROI, r"^(\d{1,3})$")
            v = int(m.group(1)) if m else None
            if v is not None and v <= STAMINA_MAX:
                return v
            time.sleep(0.3)
        return None

    def read_stamina_bar(self, tries: int = 3):
        """Chu 'N/200' trong bang Nhan Them (doc lai vai lan vi so co the dang nhay). -> int hoac None."""
        for i in range(tries):
            m = self.ocr(STAMINA_BAR_ROI, r"(\d{1,3})/200")
            if m:
                return int(m.group(1))
            time.sleep(0.4)
        return None

    def refill(self) -> bool:
        """Het the luc: Bo Sung The Luc -> bang Nhan Them -> bam x20 (dung 20 vat pham 10 The Luc = +200) -> dong.
        KHONG dong vao hang Mua KC. Nut Dung chi dung 1 vat pham (+10) nen chi la duong du phong."""
        if not self.auto_refill:
            self.log("het the luc, auto bo sung dang TAT (--no-refill)"); return False
        if self.max_refills and self.refills >= self.max_refills:
            self.log(f"da bo sung {self.refills} lan = gioi han --max-refills, khong bo sung nua"); return False
        s, x, y = self.find("refill")
        self.click(x, y, "Bo Sung The Luc")
        if not self.wait_for("x20", 4) or not self.visible("nhanthem"):
            self.shot("khong_thay_bang_NhanThem"); self.log("khong thay bang Nhan Them"); self._close_panel(); return False
        cur = self.read_stamina_bar()
        self.log(f"bang Nhan Them: the luc {cur}/200")
        s, x, y = self.find("x20")
        self.click(x, y, "x20 (dung 20 vat pham)")
        # x20 an xong thi bang Nhan Them TU DONG, nut ben phai doi lai thanh Hanh Quan
        t0 = time.time()
        while time.time() - t0 < 4 and self.visible("nhanthem"):
            time.sleep(0.3)
        self.shot("sau_x20")
        if not self.visible("nhanthem"):
            new = (cur or 0) + 200
            self.log(f"bang Nhan Them da dong sau x20 -> the luc uoc tinh {cur} + 200 = {new}")
        else:
            new = self.read_stamina_bar()
            if new is None or cur is None or new < cur + 50:
                # x20 khong an? duong du phong: bam Dung tung cai (+10) toi khi >= 200
                self.log(f"bang van mo, the luc {cur} -> {new}, thu bam Dung tung cai")
                for i in range(20):
                    s, x, y = self.find("dung")
                    if s < TARGETS["dung"][1]:
                        break
                    self.click(x, y, "Dung"); time.sleep(0.8)
                    v = self.read_stamina_bar(1)
                    if v is not None:
                        new = v
                        if v >= STAMINA_MAX:
                            break
            self.shot("bo_sung_the_luc")
            self._close_panel()
        if new is None or new < self.min_stamina:
            self.log(f"bo sung KHONG thanh cong (the luc {new})"); return False
        self.refills += 1
        self.stamina = new
        self.log(f"=== bo sung the luc lan {self.refills}: {cur} -> {new} ===")
        return True

    def _close_panel(self):
        """Dong bang Nhan Them bang nut X (KHONG dung ESC: ESC mo hop Thoat tro choi)."""
        s, x, y = self.find("closex")
        if s >= TARGETS["closex"][1]:
            self.click(x, y, "X dong bang")
            time.sleep(0.8)
        self._cancel_quit()

    def _cancel_quit(self) -> bool:
        """Neu dang hien hop 'Goi y' (Thoat tro choi? / muc tieu dang bi tap ket...) thi bam Huy. -> True neu vua xu ly."""
        img = self.grab()
        if self.visible("goiy", img) or self.visible("thoat", img):
            s, x, y = self.find("huy", img)
            if s >= TARGETS["huy"][1]:
                self.click(x, y, "HUY (hop Goi y)")
            else:
                self.esc()
            time.sleep(0.8)
            return True
        return False

    def wait_for(self, name: str, timeout: float):
        t0 = time.time()
        while time.time() - t0 < timeout and not self.stop.is_set():
            s, x, y = self.find(name)
            if s >= TARGETS[name][1]:
                return x, y
            time.sleep(0.25)
        return None

    def wait_any(self, names, timeout: float):
        """Cho 1 trong cac mau hien. -> (ten, x, y) hoac None."""
        t0 = time.time()
        while time.time() - t0 < timeout and not self.stop.is_set():
            img = self.grab()
            for n in names:
                s, x, y = self.find(n, img)
                if s >= TARGETS[n][1]:
                    return n, x, y
            time.sleep(0.25)
        return None

    def click_expect(self, name: str, label: str, expect, timeout: float, tries: int = 3):
        """Bam nut `name` roi cho 1 trong `expect` hien; khong hien thi tim lai nut va bam lai (toi da `tries`).
        Game hay NUOT cu bam dau tien sau khi doi cua so. -> (ten, x, y) hoac None."""
        for i in range(tries):
            s, x, y = self.find(name)
            if s < TARGETS[name][1]:
                if i == 0:
                    return None
                # nut da bien mat sau lan bam truoc -> co the ket qua da toi, kiem tra lan cuoi
                return self.wait_any(expect, 1.5)
            self.click(x, y, label + (f" (bam lai lan {i + 1})" if i else ""))
            m = self.wait_any(expect, timeout)
            if m:
                return m
        return None

    # ---------- cua so game ----------
    @staticmethod
    def game_hwnd():
        found = []
        def cb(h, _):
            if win32gui.IsWindowVisible(h) and win32gui.GetWindowText(h).lower().replace(" ", "") == "darkwar":
                found.append(h)
        win32gui.EnumWindows(cb, None)
        return found[0] if found else None

    def game_fg(self) -> bool:
        h = win32gui.GetForegroundWindow()
        return bool(h) and win32gui.GetWindowText(h).lower().replace(" ", "") == "darkwar"

    def bring_front(self) -> bool:
        h = self.game_hwnd()
        if not h:
            return False
        try:
            self.kb.press(Key.alt); self.kb.release(Key.alt)   # meo cho phep SetForegroundWindow
            win32gui.ShowWindow(h, win32con.SW_SHOW)
            win32gui.SetForegroundWindow(h)
        except Exception as e:
            self.log(f"khong dua game len truoc duoc: {e}")
        time.sleep(0.8)
        return self.game_fg()

    def wait_fg(self):
        """Tam dung khi game khong o truoc (anh dang xai may). Ve lai game la chay tiep."""
        while not self.stop.is_set() and not self.game_fg():
            if not self.paused_msg:
                self.log("tam dung - cua so game khong o truoc (Alt-Tab ve game de chay tiep)")
                self.paused_msg = True
            time.sleep(1.0)
        if self.paused_msg:
            self.log("chay tiep")
            self.paused_msg = False
            time.sleep(1.5)          # cho game on dinh sau khi lay lai focus

    # ---------- thao tac ----------
    def click(self, x: int, y: int, label: str = ""):
        self.wait_fg()
        if self.stop.is_set():
            return
        mouse_click_abs(x, y)
        self.log(f"click {label} ({x},{y})")

    def esc(self):
        self.kb.press(Key.esc); self.kb.release(Key.esc)
        time.sleep(0.7)

    def sleep(self, sec: float, why: str = ""):
        if why:
            self.log(f"cho {sec:.0f}s {why}")
        t0 = time.time()
        while time.time() - t0 < sec and not self.stop.is_set():
            time.sleep(0.5)

    # cho bam "ra map" de dong bang Tap Ket / the quai (ESC KHONG dong duoc, chi mo hop Thoat)
    MAP_SPOTS = ((960, 900), (300, 250), (1200, 150))

    def recover(self) -> bool:
        """Dua ve man hinh map chinh (thay kinh lup). Chi bam nhung gi NHAN RA:
        hop Thoat -> Huy; bang co nut X -> X; man toan trang (Thu...) -> mui ten quay lai;
        bang Tap Ket / the quai -> bam ra map. Man la -> ESC dung 1 lan roi cho, KHONG bam mu."""
        for i in range(6):
            img = self.grab()
            if self.visible("search", img):
                return True
            if i == 5:
                break
            if self.visible("goiy", img) or self.visible("thoat", img):
                self._cancel_quit(); continue
            if self.visible("tim", img):             # bang tim moi che kinh lup; ESC khong dong bang nay
                self.click(960, 500, "ra map de dong bang tim quai"); time.sleep(0.9); continue
            if self.visible("panel_open", img):      # bang trai dang mo che kinh lup -> dong
                self.click(320, 460, "dong bang trai"); time.sleep(0.8); continue
            if self.visible("kho_reward", img):      # overlay vat tu Kho -> bam ra vung trong
                self.click(400, 800, "dong overlay vat tu Kho"); time.sleep(1.2); continue
            if self.visible("thegioi", img):         # dang o Noi Tru An -> ve The Gioi
                s, x, y = self.find("thegioi", img); self.click(x, y, "The Gioi"); time.sleep(3.0); continue
            if self.visible("closex", img):
                s, x, y = self.find("closex", img); self.click(x, y, "X dong bang"); time.sleep(0.8); continue
            if self.visible("back", img):
                s, x, y = self.find("back", img); self.click(x, y, "mui ten quay lai"); time.sleep(1.0); continue
            if any(self.visible(n, img) for n in ("hanhquan", "hanhquan_grey", "refill", "tapket")):
                x, y = self.MAP_SPOTS[i % len(self.MAP_SPOTS)]
                self.click(x, y, "ra map de dong bang"); time.sleep(0.9); continue
            if i == 0:
                self.esc(); self._cancel_quit()
            else:
                time.sleep(1.0)      # man la: cho, khong bam mu
        self.shot("khong_ve_duoc_map")
        return False

    # ---------- doi hinh (avatar 1) ----------
    def team_out(self, img=None) -> bool:
        """Chi xac nhan doi dang di khi thay icon trang thai, khong dua vao mau nen map."""
        if img is None:
            img = self.grab()
        return any(self.visible(name, img) for name in TEAM_STATUS_TEMPLATES)

    def wait_team_home(self, min_wait: float, max_wait: float) -> bool:
        """Cho toi khi avatar 1 sach (doi ve). Cho toi thieu min_wait, toi da max_wait giay. -> True neu thay doi ve."""
        if min_wait > 0:
            self.sleep(min_wait, "toi thieu roi moi nhin avatar doi")
        t0 = time.time(); last_log = 0; no_map = 0; idle_frames = 0
        while not self.stop.is_set() and time.time() - t0 < max_wait:
            self.wait_fg()
            if self.stop.is_set():
                return False
            img = self.grab()
            if not self.visible("search", img):
                idle_frames = 0
                no_map += 1
                if no_map >= 12:            # ~1 phut khong thay map -> de one_rally tu recover
                    self.log("khong thay map khi cho doi ve -> thu recover"); return False
                time.sleep(5); continue
            no_map = 0
            if not self.team_out(img):
                idle_frames += 1
                # Icon co the bien mat ngan giua luc tap ket / di / danh / quay ve.
                if idle_frames >= 3:
                    self.log(f"avatar 1 sach 3 lan lien tiep -> doi da ve (cho {time.time() - t0:.0f}s)")
                    return True
                time.sleep(5)
                continue
            idle_frames = 0
            if time.time() - last_log >= 30:
                self.log(f"avatar 1 co icon trang thai -> doi dang di (da cho {time.time() - t0:.0f}s)"); last_log = time.time()
            time.sleep(5)
        if self.stop.is_set():
            return False
        self.log(f"cho {max_wait:.0f}s ma avatar 1 van chua sach -> cu thu tap ket (nut xam se tu bat)")
        return False

    # ---------- cham soc acc: huan luyen tiep khi trai linh xong ----------
    def _find_all(self, name: str, img, min_gap: int = 20):
        """Tat ca vi tri khop mau `name` trong ROI (cach nhau >= min_gap px). -> [(score, cx, cy)]"""
        (x0, y0, x1, y1), thr = TARGETS[name]
        g = cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY)
        r = cv2.matchTemplate(g, self.tpl[name], cv2.TM_CCOEFF_NORMED)
        th, tw = self.tpl[name].shape
        out = []
        for y, x in zip(*np.where(r >= thr)):
            cx, cy = x0 + x + tw // 2, y0 + y + th // 2
            if all(abs(cy - oy) >= min_gap or abs(cx - ox) >= min_gap for _, ox, oy in out):
                out.append((float(r[y, x]), cx, cy))
        return out

    def care_dot(self, img=None) -> bool:
        """Cham do tren tab mep trai (chi tin khi dang o map, bang trai dong)."""
        if img is None:
            img = self.grab()
        x0, y0, x1, y1 = TAB_DOT_ROI
        hsv = cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_BGR2HSV)
        red = int(((hsv[:, :, 1] > 150) & (hsv[:, :, 2] > 150) & ((hsv[:, :, 0] <= 8) | (hsv[:, :, 0] >= 172))).sum())
        return red >= 40

    def _done_rows(self, img):
        """Hang nao tren bang trai co nut TICK XANH (da hoan thanh). -> [(y, label, kind)]"""
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        rows = []
        for s, cx, cy in self._find_all("done_check", img):
            # mui ten VANG va tick XANH cung khuon nut, tam deu trang -> so SAC DO cua pixel co mau:
            # tick xanh H~41, mui ten vang H~20-22
            patch = hsv[cy - 12:cy + 12, cx - 12:cx + 12].reshape(-1, 3)
            colored = patch[(patch[:, 1] > 40) & (patch[:, 2] > 80)]
            hue = float(np.median(colored[:, 0])) if len(colored) >= 20 else -1
            if not (33 <= hue <= 85):
                continue
            for ry, label, kind in CARE_ROWS:
                if abs(cy - ry) <= 16:
                    rows.append((ry, label, kind))
        return rows

    def open_panel(self) -> bool:
        if self.visible("panel_open"):
            return True
        self.click(*PANEL_TAB, "tab bang trai")
        return self.wait_for("panel_open", 3) is not None

    def close_panel(self):
        if self.visible("panel_open"):
            self.click(320, 460, "dong bang trai"); time.sleep(0.6)

    def back_to_world(self) -> bool:
        """Tu Noi Tru An / man toan trang ve map The Gioi (thay kinh lup)."""
        for i in range(4):
            img = self.grab()
            if self.visible("search", img):
                return True
            if self.visible("back", img):
                s, x, y = self.find("back", img); self.click(x, y, "mui ten quay lai"); time.sleep(1.2); continue
            if self.visible("thegioi", img):
                s, x, y = self.find("thegioi", img); self.click(x, y, "The Gioi"); time.sleep(3.0); continue
            self._cancel_quit(); time.sleep(1.0)
        return self.recover()

    CHEST_LABELS = (("kho_label.png", "Kho", 45), ("thamhiem_label.png", "Tham Hiem Doanh Trai", 100))

    def _thamhiem_hours(self, img=None):
        """Gio tham hiem da tich = ty le phan XANH tren thanh 'Thoi gian Tham Hiem' x 8h (OCR khong doc duoc chu nay).
        -> float hoac None neu khong thay thanh."""
        if img is None:
            img = self.grab()
        x0, y0, x1, y1 = THAMHIEM_BAR_ROI
        hsv = cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_BGR2HSV)
        dark = (hsv[:, :, 2] < 120).mean(axis=0) > 0.6        # phan thanh con lai: xam toi V~98 (nen bang be V>=199)
        green = ((hsv[:, :, 0] >= 35) & (hsv[:, :, 0] <= 85) & (hsv[:, :, 1] > 100) & (hsv[:, :, 2] > 100)).mean(axis=0) > 0.6
        cols = np.where(dark | green)[0]
        if len(cols) < (x1 - x0) * 0.5:      # khong phai thanh tien do
            return None
        width = int(cols.max() - cols.min() + 1)  # ca phan chu trang "HH:MM:SS" giua thanh
        return 8.0 * float(green.sum()) / width

    def _chest_label_under(self, cx: int, cy: int, img=None):
        """Nhan nao nam ngay duoi bong bong ruong: 'Kho' / 'Tham Hiem Doanh Trai' / None (khong phai ruong can nhan)."""
        if img is None:
            img = self.grab()
        # nhan ten nha la chu TRONG THE GIOI -> to nho theo zoom cua base -> so mau o nhieu ty le
        g_full = cv2.cvtColor(img[cy + 15:cy + 95, max(0, cx - 170):cx + 170], cv2.COLOR_BGR2GRAY)
        for fn, name, half in self.CHEST_LABELS:
            t0 = cv2.imread(os.path.join(TPL_DIR, fn), 0)
            if t0 is None:
                continue
            for sc in (1.0, 1.15, 1.3, 1.5, 1.7, 1.9, 2.2, 0.85):
                t = cv2.resize(t0, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA if sc < 1 else cv2.INTER_CUBIC)
                if g_full.shape[0] < t.shape[0] or g_full.shape[1] < t.shape[1]:
                    continue
                if float(cv2.matchTemplate(g_full, t, cv2.TM_CCOEFF_NORMED).max()) >= 0.85:   # dung 1.0, nhan khac <= 0.73
                    return name
        return None

    def collect_chest(self) -> bool:
        """Vao Noi Tru An, tim bong bong RUONG tren noc Kho, bam nhan, ve The Gioi. -> True neu da nhan."""
        self.wait_fg()
        if not self.recover():
            return False
        s, x, y = self.find("noitruan")
        if s < TARGETS["noitruan"][1]:
            self.log("ruong: khong thay nut Noi Tru An"); return False
        self.click(x, y, "Noi Tru An")
        if not self.wait_for("thegioi", 6):
            self.shot("ruong_khong_vao_base"); self.log("ruong: khong vao duoc Noi Tru An"); self.back_to_world(); return False
        time.sleep(3.0)                                # base hien nha truoc, BONG BONG hien sau vai giay
        mouse_wheel(-6); time.sleep(1.5)               # thu nho het co de thay TOAN BO base (zoom cu co the che ruong duoi HUD)
        got = False
        for attempt in range(4):                       # toi da 4 bong bong / lan vao
            t_poll = time.time()
            while True:
                img = self.grab()
                hits = self._find_all("chest", img) + self._find_all("chest2", img)
                if hits or time.time() - t_poll > 8:
                    break
                time.sleep(1.0)
            # bong bong sat mep (duoi HUD) -> keo base de dua no vao giua roi quet lai
            edge = [(s, cx, cy) for s, cx, cy in hits if cx > 1760 or cx < 140 or cy < 90 or cy > 930]
            if edge and not any(140 <= cx <= 1760 and 90 <= cy <= 930 for _, cx, cy in hits):
                s, cx, cy = max(edge)
                dx, dy = max(-500, min(500, 960 - cx)), max(-350, min(350, 540 - cy))
                self.log(f"ruong: bong bong sat mep ({cx},{cy}) -> keo base {dx:+d},{dy:+d}")
                mouse_drag_abs(960, 540, 960 + dx, 540 + dy); time.sleep(1.5)
                img = self.grab()
                hits = self._find_all("chest", img) + self._find_all("chest2", img)
            target = None
            for s, cx, cy in hits:
                label = self._chest_label_under(cx, cy, img)
                if label:
                    target = (cx, cy, label); break
            if not target:
                # khong doc duoc nhan (zoom la) nhung icon RUONG khop rat ro -> van la ruong, bam
                strong = [(s, cx, cy) for s, cx, cy in hits if s >= 0.85]
                if strong:
                    s, cx, cy = max(strong)
                    kind = "Tham Hiem Doanh Trai" if any(abs(cx - hx) < 15 and abs(cy - hy) < 15 for _, hx, hy in self._find_all("chest2", img)) else "Kho"
                    target = (cx, cy, kind + "?"); self.log(f"ruong: khong doc duoc nhan duoi bong bong (zoom khac) nhung icon ruong khop {s:.2f} -> bam")
            if not target:
                if hits and attempt == 0:
                    self.shot("ruong_khong_ro_nhan"); self.log("ruong: thay bong bong nhung khong co chu Kho / Tham Hiem ben duoi -> khong bam")
                elif attempt == 0:
                    self.log("ruong: chua co bong bong ruong")
                    if time.time() - self.last_slot_shot > 1800:
                        self.last_slot_shot = time.time(); self.shot("ruong_khong_thay")
                break
            cx, cy, label = target
            self.click(cx, cy, f"bong bong RUONG ({label})")
            time.sleep(1.5)
            self.shot("ruong_sau_bam")
            if self.wait_for("thamhiem_title", 3):
                # man Tham Hiem: thanh "Thoi gian Tham Hiem" dem LEN (toi da 8h). User: chi nhan khi HET GIO
                # -> doc gio bang OCR, du --thamhiem-hours (mac dinh 7.5) moi bam Nhan
                hours = self._thamhiem_hours()
                s3, x3, y3 = self.find("nhan_btn")
                h_txt = "?" if hours is None else f"{hours:.1f}"
                # user chot 22:35 13/09: nut Nhan SANG la bam luon (thamhiem_hours mac dinh 0); dat >0 neu muon cho tich gio
                if self.thamhiem_hours > 0 and hours is not None and hours < self.thamhiem_hours:
                    self.log(f"tham hiem: moi ~{h_txt}h / 8h, cho du {self.thamhiem_hours:g}h roi nhan")
                elif s3 < TARGETS["nhan_btn"][1]:
                    self.shot("thamhiem_nhan_khong_sang"); self.log("tham hiem: du gio nhung nut Nhan khong sang (da chup anh)")
                else:
                    self.click(x3, y3, f"NHAN thuong tham hiem (~{h_txt}h)"); time.sleep(1.5)
                    self.shot("thamhiem_sau_nhan"); self._cancel_quit()
                    self.chests += 1; got = True
                    self.log(f"=== da NHAN thuong Tham Hiem sau ~{h_txt}h (lan {self.chests}) ===")
                for i in range(4):                     # X bang -> mui ten quay lai -> ve base
                    img = self.grab()
                    if self.visible("closex_th", img):
                        s2, x2, y2 = self.find("closex_th", img); self.click(x2, y2, "X dong bang Tham Hiem"); time.sleep(0.8); continue
                    if self.visible("thegioi", img):
                        break
                    if self.visible("back", img):
                        s2, x2, y2 = self.find("back", img); self.click(x2, y2, "quay lai base"); time.sleep(1.2); continue
                    time.sleep(0.6)
                if not got:
                    break                              # chua toi gio: khong lap lai bong bong nay
                time.sleep(0.8); continue
            for i in range(4):                         # bang thuong / hop la -> dong
                img = self.grab()
                if self.visible("goiy", img):
                    self._cancel_quit(); continue
                if self.visible("kho_reward", img):    # overlay thu thap vat tu cua Kho: bam ra vung trong, khong an thi ESC
                    if i == 0:
                        self.click(400, 800, "dong overlay vat tu Kho")
                    else:
                        self.esc(); self._cancel_quit()
                    time.sleep(1.2); continue
                if self.visible("closex", img):
                    s2, x2, y2 = self.find("closex", img); self.click(x2, y2, "X dong bang thuong"); time.sleep(0.8); continue
                if self.visible("back", img) and not self.visible("thegioi", img):
                    s2, x2, y2 = self.find("back", img); self.click(x2, y2, "quay lai base"); time.sleep(1.0); continue
                break
            img = self.grab()
            still = any(abs(hx - cx) < 15 and abs(hy - cy) < 15 for _, hx, hy in self._find_all("chest", img) + self._find_all("chest2", img))
            if still:
                self.log(f"ruong ({label}): bam xong bong bong van con (da chup anh)"); break
            got = True; self.chests += 1
            self.log(f"=== da nhan RUONG QUA o {label} (lan {self.chests}) ===")
            time.sleep(0.8)
        self.back_to_world()
        return got

    def care_check(self) -> bool:
        """Mo bang trai, tim hang 'Da hoan thanh' (tick xanh). Linh -> huan luyen tiep. -> True neu da lam gi."""
        self.wait_fg()
        if not self.recover():
            return False
        if not self.open_panel():
            self.shot("khong_mo_duoc_bang_trai"); self.log("khong mo duoc bang trai"); return False
        time.sleep(0.5)
        img = self.grab()
        rows = self._done_rows(img)
        if not rows:
            self.log("cham soc: chua co hang nao hoan thanh")
            self.close_panel(); return False
        self.log("cham soc: da hoan thanh -> " + ", ".join(l for _, l, _ in rows))
        self.shot("cham_soc_hoan_thanh")
        troop = [r for r in rows if r[2] == "troop"]
        if not troop:
            self.log("chi co nghien cuu/xay dung xong - CHUA co quy trinh, bo qua")
            self.close_panel(); return False
        ry, label, _ = troop[0]
        self.click(280, ry, f"tick xanh {label}")
        m = self.wait_for("huanluyen_menu", 8)
        if not m:
            self.shot("khong_thay_menu_HuanLuyen"); self.log(f"{label}: khong thay menu Huan Luyen o trai"); self.back_to_world(); return False
        time.sleep(0.4)
        r = self.click_expect("huanluyen_menu", "Huan Luyen (menu trai)", ("huanluyen_btn", "tangtoc"), 6, tries=2)
        if not r:
            self.shot("khong_mo_man_huanluyen"); self.log(f"{label}: khong mo duoc man huan luyen"); self.back_to_world(); return False
        if r[0] == "tangtoc":
            self.log(f"{label}: trai dang ban (Tang Toc), khong can huan luyen"); self.back_to_world(); return False
        r2 = self.click_expect("huanluyen_btn", "nut Huan Luyen", ("tangtoc",), 5, tries=2)
        self.shot(f"huanluyen_{label.replace(' ', '')}")
        if r2:
            self.cared += 1
            self.log(f"=== da huan luyen tiep {label} (lan {self.cared}) ===")
        else:
            self.log(f"{label}: bam Huan Luyen xong khong thay Tang Toc (thieu tai nguyen?)")
        self.back_to_world()
        return bool(r2)

    COLLECT_ICONS = (
        "collect_warrior", "collect_warrior_red", "collect_blue_helmet", "collect_cav", "collect_archer",
    )
    SLOT_KNOWN = ("heal_plus", "heal_busy", "heal_syringe", "slot_gift", "slot_target")

    def collect_healed(self, img) -> bool:
        """Chua tri xong: o canh kinh lup thanh CHAN DUNG LINH -> bam de nhan (khong thi che mat icon '+')."""
        hit = [n for n in self.COLLECT_ICONS if self.visible(n, img)]
        if not hit:
            return False
        s, x, y = self.find(hit[0], img)
        self.log(f"o canh kinh lup la chan dung linh ({hit[0]}) -> bam NHAN linh da chua")
        self.click(x, y, "nhan linh da chua")
        time.sleep(1.2)
        img2 = self.grab()
        if any(self.visible(n, img2) for n in self.COLLECT_ICONS):
            self.shot("nhan_linh_chua_doi")
            self.log("bam xong o van la chan dung (da chup anh), thu lai vong sau")
            self.recover(); return False
        self.shot("nhan_linh_xong")
        self.collected += 1
        self.log(f"=== da nhan linh chua xong (lan {self.collected}) ===")
        self.recover()
        return True

    def heal_if_needed(self) -> bool:
        """O canh kinh lup: chan dung linh -> nhan; nut '+' -> chua tri: + -> Chua Tri -> Ho Tro Lien Minh.
        -> True neu vua lam gi. Khong bao gio bam nut giua (Hoan thanh ngay = kim cuong)."""
        img = self.grab()
        if not self.visible("search", img):
            return False
        if self.collect_healed(img):
            img = self.grab()
        trigger = "heal_plus" if self.visible("heal_plus", img) else ("heal_syringe" if self.visible("heal_syringe", img) else None)
        if not trigger:
            if not any(self.visible(n, img) for n in self.SLOT_KNOWN + self.COLLECT_ICONS):
                if time.time() - self.last_slot_shot > 600:
                    self.last_slot_shot = time.time()
                    self.shot("o_canh_kinh_lup_la"); self.log("o canh kinh lup co icon LA (da chup anh), khong bam")
            return False
        self.log(f"thay nut chua tri ({'khien +' if trigger == 'heal_plus' else 'ong tiem'}) -> chua tri")
        if not self.click_expect(trigger, "nut chua tri", ("chuatri_title",), 3):
            self.shot("khong_mo_bang_ChuaTri"); self.log("bam + khong mo bang Chua Tri"); self.recover(); return False
        time.sleep(0.5)
        if self.visible("chuatri"):
            if not self.click_expect("chuatri", "Chua Tri", ("hotro",), 3):
                self.shot("ChuaTri_khong_doi_HoTro"); self.log("bam Chua Tri xong khong thay Ho Tro Lien Minh")
                self._close_heal_panel(); return False
        elif not self.visible("hotro"):
            self.shot("bang_ChuaTri_la"); self.log("bang Chua Tri khong co nut Chua Tri / Ho Tro (khong co linh bi thuong?)")
            self._close_heal_panel(); return False
        s, x, y = self.find("hotro")
        self.click(x, y, "Ho Tro Lien Minh")
        time.sleep(1.0)
        self.shot("chua_tri_xong")
        self.log("=== da chua tri + xin ho tro lien minh ===")
        self._close_heal_panel()
        return True

    def _close_heal_panel(self):
        """Bang Chua Tri nam ben trai, kinh lup van thay; dong bang bang cach bam ra map (toi da 2 lan)."""
        for spot in ((960, 900), (1200, 150)):
            if not self.visible("chuatri_title"):
                return
            self.click(*spot, "ra map de dong bang Chua Tri"); time.sleep(0.9)
        if self.visible("chuatri_title"):
            self.shot("bang_ChuaTri_khong_dong"); self.log("bang Chua Tri van mo (da chup anh)")

    def one_rally(self) -> str:
        """-> 'ok' | 'fail' | 'low' (het the luc, chua bam Hanh Quan)."""
        self.wait_fg()
        if not self.visible("tim"):
            if not self.recover():
                self.log("KHONG thay kinh lup - khong biet dang o man nao (da chup anh)")
                return "fail"
            if not self.click_expect("search", "kinh lup", ("tim",), 3):
                self.shot("khong_thay_Tim"); self.log("bam kinh lup 3 lan van khong thay nut Tim"); self.recover(); return "fail"
        if not self.select_mummy():
            self.shot("khong_chon_duoc_ZombieXacUop"); self.recover(); return "fail"
        if not self.click_expect("tim", "Tim", ("tapket",), 6):
            self.shot("khong_thay_TapKet"); self.log("khong thay nut Tap Ket (khong tim ra quai?)"); self.recover(); return "fail"
        time.sleep(0.5)          # map dang truot toi quai, cho nut on dinh roi moi bam
        r = self.click_expect("tapket", "Tap Ket", ("hanhquan", "refill", "hanhquan_grey", "goiy"), 3)
        refilled = False
        if not r:
            self.shot("khong_thay_HanhQuan")
            self.log("bam Tap Ket khong mo bang (quai dang bi nguoi khac danh?) -> bo qua, thu lai sau")
            self.recover(); return "fail"
        if r[0] == "goiy":
            self.shot("goiy_sau_TapKet")
            self.log("hop Goi y sau Tap Ket (muc tieu dang bi nguoi khac tap ket) -> HUY, tim quai khac")
            self._cancel_quit(); self.recover(); return "busy"
        if r[0] == "hanhquan_grey":
            self.log("linh/tuong CHUA VE (nut Hanh Quan xam) -> dong bang, cho roi thu lai")
            self.recover(); return "wait"
        if self.team_out():
            # Game co the tu dien doi 2 khi doi 1 chua ve; nut Hanh Quan van xanh.
            self.log("doi 1 van dang hoat dong -> cho doi ve, khong xuat quan bang doi khac")
            self.recover(); return "wait"
        if r[0] == "refill":
            # het the luc: nut Hanh Quan doi thanh "Bo Sung The Luc" cung vi tri
            self.log("het the luc: nut Hanh Quan dang la Bo Sung The Luc")
            if not self.refill():
                self.recover(); return "low"
            refilled = True
            if not self.wait_for("hanhquan", 5):
                self.shot("sau_bo_sung_khong_thay_HanhQuan"); self.log("sau bo sung van khong thay Hanh Quan")
                self.recover(); return "fail"
        m = self.wait_for("hanhquan", 2)
        time.sleep(0.4)
        # --- the luc (chi de ghi log; nut Hanh Quan hien = game da xac nhan du 15) ---
        if refilled:
            val = self.stamina                      # vua uoc tinh tu bang Nhan Them; o goc phai cap nhat cham
        else:
            val = self.read_stamina()
            if val is None:
                # nut Hanh Quan xanh = game da xac nhan >= 15; uoc tinh khong duoc thap hon muc do
                est = max(self.stamina, STAMINA_COST) if self.stamina is not None else None
                self.log(f"khong doc duoc so the luc (uoc tinh {est})")
                val = est
            else:
                self.stamina = val
            # chi giu lai du tru khi anh dat --min-stamina > 15
            if self.min_stamina > STAMINA_COST and val is not None and val < self.min_stamina:
                self.log(f"THE LUC {val} < {self.min_stamina} -> khong xuat quan (giu du tru)")
                self.recover(); return "low"
        r = self.click_expect("hanhquan", "Hanh Quan", ("search", "goiy"), 3, tries=2) if m else None
        if not r or r[0] == "goiy":
            img = self.grab()
            if (r and r[0] == "goiy") or self.visible("goiy", img):
                # "Muc tieu nay hien dang bi tap ket tan cong, xac nhan tiep tuc?" -> HUY, tim quai khac
                self.shot("goiy_sau_HanhQuan")
                self.log("muc tieu dang bi nguoi khac tap ket -> HUY, khong di chung, tim quai khac")
                self._cancel_quit(); self.recover(); return "busy"
            if self.visible("hanhquan", img):
                self.shot("HanhQuan_that_bai")
                self.log("bang Hanh Quan van mo -> chua xuat quan duoc (linh chua ve?)")
            else:
                self.shot("sau_HanhQuan_la_gi")
                self.log("sau Hanh Quan khong ve map - co bang la (da chup anh)")
            self.recover(); return "fail"
        if val is not None:
            self.stamina = val - STAMINA_COST
            self.log(f"the luc {val} -> con ~{self.stamina} (du {self.stamina // STAMINA_COST} lan nua)")
        return "ok"

    # ---------- vong lap ----------
    def on_key(self, key):
        if key == Key.f10:
            self.log("[F10] dung bot")
            self.stop.set()
            return False

    def run(self):
        kl = keyboard.Listener(on_press=self.on_key); kl.start()
        mode = ("CHI CHAM SOC ACC (khong danh zombie)" if self.no_rally else "danh Zombie Xac Uop Khong Lo") + (" + cham soc theo CHAM DO" if self.auto_care and not self.no_rally else "")
        self.log(f"bat dau: che do {mode} | max={self.max or 'vo han'} | log={self.logdir}")
        if not self.bring_front():
            self.log("KHONG thay cua so DarkWar. Mo game roi chay lai."); return
        while not self.stop.is_set() and (not self.max or self.count < self.max):
            t0 = time.time()
            if self.auto_heal:
                try:
                    self.wait_fg()
                    if self.recover():
                        self.heal_if_needed()
                except Exception as e:
                    self.log(f"loi khi chua tri: {e}")
            if self.auto_care:
                try:
                    self.wait_fg()
                    img = self.grab()
                    dot = self.visible("search", img) and self.care_dot(img)
                    due = self.care_every and time.time() - self.last_care >= self.care_every
                    if (dot and time.time() >= self.care_skip_until) or due:
                        self.last_care = time.time()
                        if dot:
                            self.log("thay CHAM DO tren tab trai -> co hang hoan thanh, mo bang xem")
                        acted = self.care_check()
                        if not acted:
                            # cham do con do nghien cuu/xay dung (chua co quy trinh) -> 15 phut sau moi xem lai
                            self.care_skip_until = time.time() + 900
                except Exception as e:
                    self.log(f"loi khi cham soc acc: {e}"); self.back_to_world()
                if self.chest_every and time.time() - self.last_chest >= self.chest_every:
                    self.last_chest = time.time()
                    try:
                        self.collect_chest()
                    except Exception as e:
                        self.log(f"loi khi nhan ruong: {e}"); self.back_to_world()
            if self.no_rally:
                # che do CHI CHAM SOC: kiem tra nut chua tri moi 5 giay
                self.sleep(5, "(che do cham soc, khong danh zombie)")
                continue
            # Tim ngay khi bat dau. Chi doi theo avatar SAU khi da xuat quan thanh cong.
            # Neu doi dang di tu truoc, nut Hanh Quan xam se xac nhan va cho troops_wait.
            # Khong cho them mot lan nua o day sau wait_team_home cua vong truoc.
            if self.stop.is_set():
                break
            r = self.one_rally()
            if self.stop.is_set():
                break
            if r == "wait":
                self.fails = 0
                self.sleep(self.troops_wait, "cho linh ve roi thu lai")
                continue
            if r == "busy":
                self.fails = 0
                self.busy += 1
                self.sleep(self.busy_wait, f"roi tim quai khac (quai bi nguoi khac tap ket lan {self.busy})")
                continue
            if r == "low":
                self.fails = 0
                if self.stop_low:
                    self.log("het the luc -> dung (--stop-low)"); break
                self.sleep(self.regen_wait_min * 60, f"cho the luc hoi ({self.regen_wait_min:.0f} phut) roi xem lai")
                continue
            if r == "ok":
                self.count += 1; self.fails = 0
                self.log(f"=== tap ket #{self.count} da xuat quan ===")
                self.shot(f"rally{self.count:03d}_ok")
                # cho doi ve theo AVATAR 1: toi thieu min_wait, toi da cycle giay
                self.wait_team_home(self.min_wait, self.cycle)
            else:
                self.fails += 1
                if self.fails >= self.max_fails:
                    self.log(f"that bai {self.fails} lan lien tiep -> dung. Xem anh trong {self.logdir}")
                    break
                self.sleep(self.retry_wait, f"roi thu lai (lan hong {self.fails}/{self.max_fails})")
        self.log(f"ket thuc: {self.count} lan tap ket")
        kl.stop(); self.logf.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--cycle", type=float, default=400, help="TOI DA cho doi ve (nhin avatar 1) truoc khi cu thu tap ket (mac dinh 400s)")
    ap.add_argument("--min-wait", type=float, default=30, help="sau khi xuat quan cho toi thieu bao nhieu giay roi moi bat dau nhin avatar 1 (mac dinh 30)")
    ap.add_argument("--max", type=int, default=0, help="so lan tap ket toi da (0 = vo han)")
    ap.add_argument("--retry", type=float, default=20, help="giay cho roi thu lai khi hong (mac dinh 20)")
    ap.add_argument("--max-fails", type=int, default=12, help="hong lien tiep bao nhieu lan thi dung (mac dinh 12 = ~4 phut)")
    ap.add_argument("--min-stamina", type=int, default=STAMINA_COST, help="the luc duoi muc nay thi khong xuat quan (mac dinh 15)")
    ap.add_argument("--regen-wait", type=float, default=20, help="het the luc thi cho bao nhieu PHUT roi xem lai (mac dinh 20)")
    ap.add_argument("--stop-low", action="store_true", help="het the luc thi dung han thay vi cho")
    ap.add_argument("--no-refill", action="store_true", help="KHONG tu bo sung the luc bang vat pham")
    ap.add_argument("--max-refills", type=int, default=10, help="toi da bao nhieu lan bo sung (x20 vat pham) moi lan chay (mac dinh 10, 0 = vo han)")
    ap.add_argument("--no-heal", action="store_true", help="KHONG tu chua tri linh bi thuong")
    ap.add_argument("--troops-wait", type=float, default=30, help="linh chua ve (Hanh Quan xam) thi cho bao nhieu giay roi thu lai (mac dinh 30)")
    ap.add_argument("--busy-wait", type=float, default=15, help="quai dang bi nguoi khac tap ket (bot bam Huy) thi cho bao nhieu giay roi tim lai (mac dinh 15)")
    ap.add_argument("--care-every", type=float, default=0, help="DU PHONG: moi bao nhieu GIAY mo bang trai du khong thay cham do (mac dinh 0 = chi theo cham do)")
    ap.add_argument("--no-care", action="store_true", help="KHONG cham soc acc (khong mo bang trai / huan luyen tiep)")
    ap.add_argument("--no-rally", action="store_true", help="CHI cham soc acc (huan luyen tiep + chua tri), KHONG danh zombie")
    ap.add_argument("--chest-every", type=float, default=1800, help="moi bao nhieu GIAY vao Noi Tru An nhan ruong qua tren Kho (mac dinh 1800, 0 = tat)")
    ap.add_argument("--thamhiem-hours", type=float, default=0, help="ruong Tham Hiem: 0 = nut Nhan sang la bam (mac dinh); >0 = cho du bay nhieu GIO tham hiem moi bam")
    a = ap.parse_args()
    Bot(a.cycle, a.max, a.retry, a.max_fails, a.min_stamina, a.regen_wait, a.stop_low,
        not a.no_refill, a.max_refills, not a.no_heal, a.troops_wait, a.busy_wait, a.min_wait, a.care_every,
        a.no_rally, not a.no_care, 0 if a.no_care else a.chest_every, a.thamhiem_hours).run()
