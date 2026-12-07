# -*- coding: utf-8 -*-
"""Send one attack from the current map target and issue Return once."""
from __future__ import annotations

import argparse
import ctypes
import sys
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOG_ROOT = HERE / "bot_logs"
ATTACK = (474, 760)
MARCH = (1640, 680)
RETURN = (1050, 903)
WAIT_TARGET_MENU = 0.45
WAIT_TEAM_PANEL = 0.65
WAIT_AFTER_MARCH = 0.30  # travel 0.50 s minus 0.20 s before arrival

user32 = ctypes.windll.user32 if sys.platform == "win32" else None
VK_ESCAPE = 0x1B
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004


def log(message: str) -> None:
    stamp = datetime.now().strftime("%H:%M:%S")
    line = f"[{stamp}] {message}"
    print(line, flush=True)
    if LOG_FILE:
        with LOG_FILE.open("a", encoding="utf-8") as f:
            f.write(line + "\n")


LOG_FILE: Path | None = None


def esc_pressed() -> bool:
    return bool(user32.GetAsyncKeyState(VK_ESCAPE) & 0x8000)


def game_is_foreground() -> bool:
    hwnd = user32.GetForegroundWindow()
    pid = ctypes.c_ulong()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    if not pid.value:
        return False
    handle = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid.value)
    if not handle:
        return False
    try:
        path = ctypes.create_unicode_buffer(1024)
        size = ctypes.c_ulong(len(path))
        return bool(ctypes.windll.kernel32.QueryFullProcessImageNameW(handle, 0, path, ctypes.byref(size))) and Path(path.value).name.lower() == "darkwar.exe"
    finally:
        ctypes.windll.kernel32.CloseHandle(handle)


def wait_for_game(timeout: float = 30.0) -> bool:
    log("Chờ DarkWar ở phía trước; nhấn Esc để hủy.")
    deadline = time.perf_counter() + timeout
    while not game_is_foreground():
        if esc_pressed():
            log("Đã hủy trước khi thao tác.")
            return False
        if time.perf_counter() >= deadline:
            log("DarkWar chưa ở phía trước; không bấm gì.")
            return False
        time.sleep(0.05)
    return True


def click_at(point: tuple[int, int], label: str) -> bool:
    if not game_is_foreground():
        log(f"Dừng an toàn: DarkWar mất tiêu điểm trước bước {label}.")
        return False
    if esc_pressed():
        log("Đã hủy bằng Esc.")
        return False
    x, y = point
    user32.SetCursorPos(x, y)
    time.sleep(0.025)
    user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
    time.sleep(0.035)
    user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
    log(f"Đã bấm {label} tại ({x}, {y}).")
    return True


def wait_step(seconds: float, description: str) -> bool:
    log(description)
    end = time.perf_counter() + seconds
    while time.perf_counter() < end:
        if esc_pressed():
            log("Đã hủy bằng Esc.")
            return False
        time.sleep(0.005)
    return game_is_foreground()


def main() -> int:
    global LOG_FILE
    if sys.platform != "win32":
        print("Chế độ này chỉ chạy trên Windows.")
        return 1

    ap = argparse.ArgumentParser(description="Đánh mục tiêu một lần rồi bấm Trở về.")
    ap.add_argument("--x", type=int, default=545, help="tọa độ X mục tiêu trên màn hình 1920×1080")
    ap.add_argument("--y", type=int, default=555, help="tọa độ Y mục tiêu trên màn hình 1920×1080")
    args = ap.parse_args()
    if not (0 <= args.x < 1920 and 0 <= args.y < 1080):
        ap.error("tọa độ mục tiêu phải nằm trong màn hình 1920×1080")

    log_dir = LOG_ROOT / datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    suffix = 1
    while log_dir.exists():
        log_dir = LOG_ROOT / f"{datetime.now():%Y-%m-%d_%H-%M-%S}_{suffix}"
        suffix += 1
    log_dir.mkdir(parents=True, exist_ok=True)
    LOG_FILE = log_dir / "log.txt"
    log("Bắt đầu chế độ đánh một lần.")
    log(f"Mục tiêu tại ({args.x}, {args.y}); đội hình hiện đang chọn sẽ được dùng.")

    if not wait_for_game():
        return 1
    if not click_at((args.x, args.y), "mục tiêu"):
        return 1
    if not wait_step(WAIT_TARGET_MENU, "Chờ menu mục tiêu mở..."):
        log("Dừng: mất tiêu điểm hoặc đã hủy.")
        return 1
    if not click_at(ATTACK, "Công"):
        return 1
    if not wait_step(WAIT_TEAM_PANEL, "Chờ bảng đội hình mở..."):
        log("Dừng: mất tiêu điểm hoặc đã hủy.")
        return 1
    if not click_at(MARCH, "Hành Quân"):
        return 1
    if not wait_step(WAIT_AFTER_MARCH, "Chờ 0,30 giây để bấm Trở về trước khi xe tới..."):
        log("Dừng trước bước Trở về do mất tiêu điểm hoặc đã hủy.")
        return 1
    if not click_at(RETURN, "Trở về (một lần)"):
        return 1
    log("Hoàn tất chuỗi đánh một lần.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
