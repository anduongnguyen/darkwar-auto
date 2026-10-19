# -*- coding: utf-8 -*-
"""
sheet.py - Dong ban ghi thanh "contact sheet" de Claude doc nhanh.

  python sheet.py recordings/<thu-muc>

Ra:
  <thu-muc>/sheets/sheet_01.jpg ...  moi to 8 su kien click/keo: tren = anh LUC bam (danh dau diem bam),
                                     duoi = anh 0.6s SAU do (ket qua)
  <thu-muc>/summary.txt              dong thoi gian: moc, click, keo, phim, doi cua so
"""
import json, os, sys

import cv2
import numpy as np

CELL_W, CELL_H = 480, 270
COLS, ROWS = 4, 2          # 8 su kien / to
CAP = 26                   # dai chu thich


def load(rec):
    evs = [json.loads(l) for l in open(os.path.join(rec, "events.jsonl"), encoding="utf-8") if l.strip()]
    after = {e["of"]: e["frame"] for e in evs if e["type"] == "after"}
    acts = [e for e in evs if e["type"] in ("click", "drag")]
    return evs, acts, after


def thumb(rec, name, ev=None):
    img = cv2.imread(os.path.join(rec, "frames", name)) if name else None
    if img is None:
        return np.full((CELL_H, CELL_W, 3), 40, np.uint8)
    H, W = img.shape[:2]
    if ev is not None:
        sx, sy = CELL_W / W, CELL_H / H
        img = cv2.resize(img, (CELL_W, CELL_H), interpolation=cv2.INTER_AREA)
        x, y = int(ev["x"] * sx), int(ev["y"] * sy)
        cv2.circle(img, (x, y), 9, (0, 0, 255), 2)
        cv2.circle(img, (x, y), 2, (0, 0, 255), -1)
        if ev["type"] == "drag":
            x2, y2 = int(ev["x2"] * sx), int(ev["y2"] * sy)
            cv2.arrowedLine(img, (x, y), (x2, y2), (0, 255, 255), 2, tipLength=0.2)
    else:
        img = cv2.resize(img, (CELL_W, CELL_H), interpolation=cv2.INTER_AREA)
    return img


def caption(text, w=CELL_W):
    bar = np.zeros((CAP, w, 3), np.uint8)
    cv2.putText(bar, text, (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (255, 255, 255), 1, cv2.LINE_AA)
    return bar


def build(rec):
    evs, acts, after = load(rec)
    out = os.path.join(rec, "sheets")
    os.makedirs(out, exist_ok=True)
    per = COLS * ROWS
    cell_h = CAP + CELL_H + CELL_H
    n_sheets = 0
    for s in range(0, len(acts), per):
        chunk = acts[s:s + per]
        canvas = np.full((ROWS * cell_h, COLS * CELL_W, 3), 20, np.uint8)
        for i, ev in enumerate(chunk):
            r, c = divmod(i, COLS)
            idx = s + i + 1
            txt = f"#{idx} t={ev['t']:.1f}s {ev['type']} ({ev['x']},{ev['y']})"
            if ev["type"] == "drag":
                txt += f"->({ev['x2']},{ev['y2']})"
            if ev.get("hold", 0) > 0.4:
                txt += f" hold{ev['hold']:.1f}"
            top = thumb(rec, ev.get("before"), ev)
            bot = thumb(rec, after.get(ev["t"]))
            cell = np.vstack([caption(txt), top, bot])
            y0, x0 = r * cell_h, c * CELL_W
            canvas[y0:y0 + cell_h, x0:x0 + CELL_W] = cell
        n_sheets += 1
        cv2.imwrite(os.path.join(out, f"sheet_{n_sheets:02d}.jpg"), canvas, [cv2.IMWRITE_JPEG_QUALITY, 82])

    # summary
    lines = []
    last_t = 0.0
    for e in evs:
        t = e["t"]
        if e["type"] == "marker":
            lines.append(f"\n=== MOC #{e['n']} @ {t:.1f}s ===")
        elif e["type"] in ("click", "drag"):
            n = acts.index(e) + 1
            gap = t - last_t
            last_t = t
            extra = f" -> ({e['x2']},{e['y2']}) {e.get('dist', 0):.0f}px" if e["type"] == "drag" else ""
            hold = f" hold={e['hold']:.2f}" if e.get("hold", 0) > 0.4 else ""
            lines.append(f"#{n:<4} {t:7.1f}s (+{gap:4.1f}) {e['type']:5} {e['button']:5} ({e['x']},{e['y']}){extra}{hold}")
        elif e["type"] == "scroll":
            lines.append(f"      {t:7.1f}s scroll dy={e['dy']} @({e['x']},{e['y']})")
        elif e["type"] == "key":
            lines.append(f"      {t:7.1f}s key {e['key']}")
        elif e["type"] == "focus":
            lines.append(f"      {t:7.1f}s {'[GAME]' if e['game'] else '[khac]'} {e.get('title', '')}")
    with open(os.path.join(rec, "summary.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"{len(acts)} su kien click/keo -> {n_sheets} to trong {out}\nsummary: {os.path.join(rec, 'summary.txt')}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    build(sys.argv[1])
