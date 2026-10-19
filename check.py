# -*- coding: utf-8 -*-
"""check.py - Tom tat suc khoe bot de Claude canh moi 15 phut.  python check.py [--tail N]"""
import argparse, os, re, subprocess, sys, time
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
LOGS = os.path.join(HERE, "bot_logs")


def bot_procs():
    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                          "Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | "
                          "Where-Object { $_.CommandLine -match 'bot.py' } | "
                          "ForEach-Object { \"$($_.ProcessId)|$($_.CreationDate)|$($_.CommandLine)\" }"],
                         capture_output=True, text=True).stdout.strip()
    return [l for l in out.splitlines() if l.strip()]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--tail", type=int, default=25); a = ap.parse_args()
    now = datetime.now()
    print(f"=== {now:%Y-%m-%d %H:%M:%S} ===")
    procs = bot_procs()
    print("BOT PROCESS:", procs if procs else "KHONG CHAY")
    runs = sorted(d for d in os.listdir(LOGS) if os.path.isdir(os.path.join(LOGS, d)))
    if not runs:
        print("chua co log"); return
    d = os.path.join(LOGS, runs[-1]); lines = open(os.path.join(d, "log.txt"), encoding="utf-8").read().splitlines()
    print("LOG MOI NHAT:", runs[-1], f"({len(lines)} dong)")
    last_t = None
    if lines:
        m = re.match(r"\[(\d\d:\d\d:\d\d)\]", lines[-1])
        if m:
            h, mi, s = map(int, m.group(1).split(":")); last = now.replace(hour=h, minute=mi, second=s)
            age = (now - last).total_seconds(); last_t = m.group(1)
            print(f"DONG CUOI: {last_t} (cach day {age/60:.1f} phut)" + ("  <-- IM LANG > 6 phut, kiem tra!" if age > 360 else ""))
    n_ok = sum("da xuat quan" in l for l in lines); n_heal = sum("da chua tri" in l for l in lines)
    n_refill = sum("bo sung the luc lan" in l for l in lines); n_fail = sum("roi thu lai (lan hong" in l for l in lines)
    n_wait = sum("cho linh ve roi thu lai" in l for l in lines); n_low = sum("cho the luc hoi" in l for l in lines)
    ended = [l for l in lines if "ket thuc:" in l or "-> dung" in l or "dung bot" in l]
    n_train = sum("da huan luyen tiep" in l for l in lines); n_collect = sum("da nhan linh" in l for l in lines)
    n_chest = sum("da nhan RUONG" in l for l in lines) + sum("da NHAN thuong Tham Hiem" in l for l in lines)
    n_err = sum("loi khi" in l for l in lines)
    print(f"TAP KET OK: {n_ok} | CHUA TRI: {n_heal} | BO SUNG: {n_refill} | CHO LINH: {n_wait} | HONG: {n_fail} | HET THE LUC CHO: {n_low}")
    print(f"CHAM SOC -> HUAN LUYEN TIEP: {n_train} | NHAN LINH: {n_collect} | RUONG: {n_chest} | LOI EXCEPTION: {n_err}")
    stam = [l for l in lines if "the luc " in l and "-> con" in l]
    if stam: print("THE LUC GAN NHAT:", stam[-1].split("] ", 1)[1])
    if ended: print("DA KET THUC:", ended[-1])
    routine = ("rally", "chua_tri_xong", "sau_x20", "bo_sung_the_luc", "ruong_sau_bam", "thamhiem_sau_nhan", "huanluyen_", "cham_soc_hoan_thanh", "nhan_linh")
    shots = sorted(f for f in os.listdir(d) if f.endswith(".jpg") and not any(r in f for r in routine))
    if shots: print("ANH LOI:", ", ".join(shots[-8:]))
    print(f"--- {a.tail} dong cuoi ---")
    for l in lines[-a.tail:]:
        print(l)


if __name__ == "__main__":
    main()
