# -*- coding: utf-8 -*-
"""gui.py - Bảng điều khiển Auto Dark War (Tkinter, không cần cài thêm gì).

Chạy:  pythonw gui.py   (hoặc bấm đúp auto.bat)
- Tích chọn: Auto đánh zombie / Auto chăm acc / đánh mục tiêu một lần
- BẮT ĐẦU: chạy chế độ đã chọn, cửa sổ tự thu nhỏ để không đè lên game
- DỪNG: tắt bot (hoặc bấm F10 ngay trong game)
"""
import os, re, subprocess, sys, time, tkinter as tk
from tkinter import ttk, messagebox

HERE = os.path.dirname(os.path.abspath(__file__))
BOT = os.path.join(HERE, "bot.py")
ATTACK_ONCE = os.path.join(HERE, "attack_once.py")
LOGS = os.path.join(HERE, "bot_logs")
PY = sys.executable.replace("pythonw.exe", "python.exe")
CREATE_NO_WINDOW = 0x08000000


def build_args(zombie: bool, care: bool):
    args = []
    if not zombie:
        args.append("--no-rally")
    if not care:
        args += ["--no-care", "--no-heal"]
    return args


def external_bots():
    """PID của các bot Dark War đang chạy ngoài GUI."""
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command",
                              "Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | "
                              "Where-Object { $_.CommandLine -match '(bot|attack_once)\\.py' } | ForEach-Object { $_.ProcessId }"],
                             capture_output=True, text=True, creationflags=CREATE_NO_WINDOW, timeout=15).stdout
        return [int(x) for x in out.split() if x.strip().isdigit()]
    except Exception:
        return []


def newest_log():
    if not os.path.isdir(LOGS):
        return None
    runs = sorted(d for d in os.listdir(LOGS) if os.path.isdir(os.path.join(LOGS, d)))
    return os.path.join(LOGS, runs[-1], "log.txt") if runs else None


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Auto Dark War")
        self.geometry("600x650")
        self.minsize(560, 580)
        self.proc = None
        self.mode = ""
        self.start_time = None
        self.log_path = None
        self.ext_pids = []
        self._build()
        self.ext_pids = external_bots()          # bot dang chay san (mo tu dong lenh) -> cho phep DUNG
        if self.ext_pids:
            self.status.configure(text=f"● Đang chạy (mở ngoài GUI, PID {self.ext_pids[0]})", foreground="#080")
            self.b_stop.configure(state="normal")
        self.after(1000, self._tick)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ---------- giao dien ----------
    def _build(self):
        pad = {"padx": 12, "pady": 6}
        top = ttk.Frame(self); top.pack(fill="x", **pad)
        ttk.Label(top, text="AUTO DARK WAR", font=("Segoe UI", 16, "bold")).pack(side="left")
        self.status = ttk.Label(top, text="● Đang dừng", foreground="#b00", font=("Segoe UI", 11, "bold"))
        self.status.pack(side="right")

        box = ttk.LabelFrame(self, text="Chọn tính năng"); box.pack(fill="x", **pad)
        self.v_zombie = tk.BooleanVar(value=False)
        self.v_care = tk.BooleanVar(value=True)
        self.v_one_hit = tk.BooleanVar(value=False)
        self._zombie_check = ttk.Checkbutton(box, text="Auto đánh Zombie Xác Ướp Khổng Lồ",
                        variable=self.v_zombie)
        self._zombie_check.pack(anchor="w", padx=10, pady=4)
        ttk.Label(box, foreground="#555", wraplength=490,
                  text="Chọn tab Tập Kết và cấp quái trong game. Bot tự chọn Xác Ướp, bổ sung thể lực và chờ đội về.").pack(anchor="w", padx=10, pady=(0, 4))
        self._care_check = ttk.Checkbutton(box, text="Auto chăm acc  (huấn luyện lính tiếp khi xong + chữa trị lính bị thương)",
                        variable=self.v_care)
        self._care_check.pack(anchor="w", padx=10, pady=4)
        ttk.Label(box, foreground="#555",
                  text="Bot chỉ mở bảng trái khi thấy CHẤM ĐỎ báo hoàn thành trên tab mép trái, không mở định kỳ.").pack(anchor="w", padx=10, pady=(0, 6))

        ttk.Separator(box).pack(fill="x", padx=10, pady=(2, 5))
        ttk.Checkbutton(box, text="Auto đánh mục tiêu 1 lần rồi Trở về",
                        variable=self.v_one_hit, command=self._toggle_one_hit).pack(anchor="w", padx=10, pady=3)
        ttk.Label(box, foreground="#555", wraplength=540,
                  text="Tự bấm mục tiêu → Công → Hành Quân → Trở về một lần. Dùng đội hình đang chọn trong game; chờ 0,30 giây sau khi xuất quân.").pack(anchor="w", padx=10, pady=(0, 4))
        coords = ttk.Frame(box); coords.pack(anchor="w", padx=10, pady=(0, 6))
        ttk.Label(coords, text="Tọa độ mục tiêu X:").pack(side="left")
        self.target_x = tk.StringVar(value="545")
        self.target_y = tk.StringVar(value="555")
        self.target_x_entry = ttk.Entry(coords, textvariable=self.target_x, width=6, state="disabled")
        self.target_x_entry.pack(side="left", padx=(4, 10))
        ttk.Label(coords, text="Y:").pack(side="left")
        self.target_y_entry = ttk.Entry(coords, textvariable=self.target_y, width=6, state="disabled")
        self.target_y_entry.pack(side="left", padx=4)
        ttk.Label(coords, text="(game 1920×1080)", foreground="#555").pack(side="left", padx=6)

        btns = ttk.Frame(self); btns.pack(fill="x", **pad)
        style = ttk.Style(self)
        style.configure("Go.TButton", font=("Segoe UI", 12, "bold"), padding=8)
        style.configure("Stop.TButton", font=("Segoe UI", 12, "bold"), padding=8)
        self.b_start = ttk.Button(btns, text="▶  BẮT ĐẦU", style="Go.TButton", command=self.start)
        self.b_start.pack(side="left", expand=True, fill="x", padx=(0, 6))
        self.b_stop = ttk.Button(btns, text="■  DỪNG", style="Stop.TButton", command=self.stop, state="disabled")
        self.b_stop.pack(side="left", expand=True, fill="x", padx=(6, 0))

        self.summary = ttk.Label(self, text="", font=("Segoe UI", 10))
        self.summary.pack(fill="x", padx=12)

        logbox = ttk.LabelFrame(self, text="Nhật ký bot"); logbox.pack(fill="both", expand=True, **pad)
        self.log = tk.Text(logbox, height=12, font=("Consolas", 9), state="disabled", wrap="none")
        sb = ttk.Scrollbar(logbox, command=self.log.yview); self.log.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y"); self.log.pack(fill="both", expand=True)

        ttk.Label(self, foreground="#555", wraplength=520, justify="left",
                  text="Khi chạy, cửa sổ này tự thu nhỏ để không đè lên game. Muốn dừng: mở lại từ thanh taskbar rồi bấm DỪNG, "
                       "hoặc bấm F10 ngay trong game. Chế độ đánh một lần sẽ dừng nếu DarkWar mất tiêu điểm.").pack(fill="x", padx=12, pady=(0, 8))

    # ---------- dieu khien ----------
    def _toggle_one_hit(self):
        state = "disabled" if self.v_one_hit.get() else "normal"
        self._zombie_check.configure(state=state)
        self._care_check.configure(state=state)
        coord_state = "normal" if self.v_one_hit.get() else "disabled"
        self.target_x_entry.configure(state=coord_state)
        self.target_y_entry.configure(state=coord_state)

    def start(self):
        if self.proc and self.proc.poll() is None:
            return
        one_hit = self.v_one_hit.get()
        if one_hit:
            try:
                x, y = int(self.target_x.get()), int(self.target_y.get())
                if not (0 <= x < 1920 and 0 <= y < 1080):
                    raise ValueError
            except ValueError:
                messagebox.showwarning("Tọa độ chưa đúng", "Nhập X và Y trong phạm vi màn hình 1920×1080."); return
            zombie, care = False, False
        else:
            zombie, care = self.v_zombie.get(), self.v_care.get()
        if not one_hit and not zombie and not care:
            messagebox.showwarning("Chưa chọn", "Tích ít nhất một tính năng đã anh."); return
        pids = external_bots()
        if pids:
            if not messagebox.askyesno("Bot đang chạy", f"Có bot Dark War đang chạy (PID {pids}). Tắt nó rồi chạy theo lựa chọn mới?"):
                return
            self._kill(pids)
        try:
            if one_hit:
                args = ["--x", str(x), "--y", str(y)]
                self.proc = subprocess.Popen([PY, ATTACK_ONCE] + args, cwd=HERE, creationflags=CREATE_NO_WINDOW)
                mode = "đánh một lần"
                self._append(f"[GUI] chạy: attack_once.py {' '.join(args)}\n")
            else:
                args = build_args(zombie, care)
                self.proc = subprocess.Popen([PY, BOT] + args, cwd=HERE, creationflags=CREATE_NO_WINDOW)
                mode = " + ".join(n for n, on in (("zombie", zombie), ("chăm acc", care)) if on)
                self._append(f"[GUI] chạy: python bot.py {' '.join(args)}\n")
        except Exception as e:
            messagebox.showerror("Không chạy được", str(e)); return
        self.start_time = time.time(); self.log_path = None
        self.mode = mode
        self._set_running(True, mode)
        self.after(1500, self.iconify)          # nhuong man hinh cho game

    def stop(self):
        if self.proc and self.proc.poll() is None:
            try:
                self.proc.terminate()
            except Exception:
                pass
        self._kill(external_bots())
        self.proc = None
        self._set_running(False)
        self._append("[GUI] đã dừng bot\n")

    def _kill(self, pids):
        for pid in pids:
            try:
                subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True, creationflags=CREATE_NO_WINDOW, timeout=10)
            except Exception:
                pass

    def _set_running(self, on: bool, mode: str = ""):
        if on:
            self.status.configure(text=f"● Đang chạy: {mode}", foreground="#080")
            self.b_start.configure(state="disabled"); self.b_stop.configure(state="normal")
        else:
            self.status.configure(text="● Đang dừng", foreground="#b00")
            self.b_start.configure(state="normal"); self.b_stop.configure(state="disabled")

    # ---------- theo doi ----------
    def _tick(self):
        try:
            running_here = self.proc is not None and self.proc.poll() is None
            if self.proc is not None and not running_here:
                code = self.proc.returncode
                self._append(f"[GUI] {self.mode or 'bot'} đã kết thúc (mã {code})\n"); self.proc = None; self.mode = ""; self._set_running(False)
            if self.proc is None:
                pids = external_bots() if int(time.time()) % 10 == 0 else self.ext_pids
                self.ext_pids = pids
                if pids and self.b_stop["state"] == "disabled":
                    self.status.configure(text=f"● Đang chạy (mở ngoài GUI, PID {pids[0]})", foreground="#080")
                    self.b_stop.configure(state="normal")
            self._refresh_log()
        except Exception:
            pass
        self.after(2000, self._tick)

    def _refresh_log(self):
        p = newest_log()
        if not p:
            return
        if self.start_time and os.path.getmtime(os.path.dirname(p)) < self.start_time - 5 and self.proc:
            return                               # log cu, bot moi chua tao thu muc
        try:
            lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
        except Exception:
            return
        n_ok = sum("da xuat quan" in l for l in lines); n_heal = sum("da chua tri" in l for l in lines)
        n_train = sum("da huan luyen tiep" in l for l in lines); n_refill = sum("bo sung the luc lan" in l for l in lines)
        n_fail = sum("roi thu lai (lan hong" in l for l in lines)
        self.summary.configure(text=f"Tập kết: {n_ok}   Bổ sung thể lực: {n_refill}   Chữa trị: {n_heal}   Huấn luyện tiếp: {n_train}   Hỏng: {n_fail}")
        tail = "\n".join(lines[-40:])
        if tail != getattr(self, "_last_tail", None):
            self._last_tail = tail
            self.log.configure(state="normal"); self.log.delete("1.0", "end"); self.log.insert("end", tail + "\n")
            self.log.see("end"); self.log.configure(state="disabled")

    def _append(self, s: str):
        self.log.configure(state="normal"); self.log.insert("end", s); self.log.see("end"); self.log.configure(state="disabled")

    def _on_close(self):
        if (self.proc and self.proc.poll() is None) or external_bots():
            if messagebox.askyesno("Thoát", "Bot đang chạy. Tắt bot rồi đóng bảng?"):
                self.stop(); self.destroy()
            return
        self.destroy()


if __name__ == "__main__":
    App().mainloop()
