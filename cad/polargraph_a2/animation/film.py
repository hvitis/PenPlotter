"""Add callouts and the caption band to the rendered frames and encode the film.

python3 film.py FRAMES_DIR OUT.mp4 --lang en|pl        whole film
python3 film.py FRAMES_DIR OUT_DIR --lang en --frames 100,900   single PNG frames, to check the layout
Needs Pillow, ffmpeg and a macOS font (change FONT elsewhere).
"""
import argparse
import json
import subprocess
from functools import partial
from multiprocessing import Pool
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import rig

FPS, W, H, BAND = 24, 1600, 760, 140
SHEET, DEEP, SOFT, LINE, WHITE = "#2a2018", "#1d1610", "#d8c7b0", "#554233", "#f6efe3"
ACCENT = "#d7a56d"
FONT = "/System/Library/Fonts/Avenir Next Condensed.ttc"
BOLD, MEDIUM = 2, 5  # faces in the collection
STARTS = rig.starts()


def font(size, face):
    return ImageFont.truetype(FONT, size, index=face)


def callouts(im, labels, lang):
    """Same placement rule as assets/polargraph3d/guide.js."""
    f, items = font(26, BOLD), []
    layer = Image.new("RGBA", im.size, (255, 255, 255, 0))
    d = ImageDraw.Draw(layer)
    for x, y, a, en, pl in labels:
        text = (en, pl)[lang == "pl"]
        items.append(dict(x=x * W, y=y * H, a=int(255 * a), text=text, w=d.textlength(text, font=f) + 24, h=40))
    for side in (0, 1):
        col = sorted((p for p in items if (p["x"] > W / 2) == bool(side)), key=lambda p: p["y"])
        for i, p in enumerate(col):
            p["ty"] = p["y"] - 38 if not i else max(p["y"] - 38, col[i - 1]["ty"] + 48)
        over = max(0, col[-1]["ty"] + 48 - H) if col else 0
        for p in col:
            y = max(10, p["ty"] - over)
            x = min(W - p["w"] - 10, max(10, p["x"] + 80 if side else p["x"] - 80 - p["w"]))
            ink, card = (248, 242, 232, p["a"]), (42, 32, 24, p["a"])
            edge = (184, 146, 98, p["a"])
            d.line([(p["x"], p["y"]), (x if side else x + p["w"], y + 20)], fill=edge, width=3)
            d.ellipse([p["x"] - 6, p["y"] - 6, p["x"] + 6, p["y"] + 6], fill=edge)
            d.rounded_rectangle([x, y, x + p["w"], y + 40], 7, fill=ink, outline=edge, width=2)
            d.text((x + 12, y + 20), p["text"], font=f, fill=card, anchor="lm")
    return Image.alpha_composite(im.convert("RGBA"), layer).convert("RGB")


def frame(row, folder, lang):
    n, i = row["n"], row["step"]
    out = Image.new("RGB", (W, H + BAND), SHEET)
    with Image.open(folder / f"{n:05d}.png") as im:
        out.paste(callouts(im, row["labels"], lang) if row["labels"] else im.convert("RGB"))
    d, step = ImageDraw.Draw(out), rig.STEPS[i]
    k = lang == "pl"
    d.rectangle([0, H, W, H + 8], fill=DEEP)
    for j, s in enumerate(rig.STEPS):  # one progress segment per step
        a, b = STARTS[j] / rig.TOTAL * W, (STARTS[j] + s["dur"]) / rig.TOTAL * W
        done = min(b - 3, n / FPS / rig.TOTAL * W)
        d.rectangle([a, H, b - 3, H + 8], fill=LINE)
        if done > a:
            d.rectangle([a, H, done, H + 8], fill=ACCENT)
    d.text((40, H + 50), step["title"][k], font=font(42, BOLD), fill=WHITE, anchor="lm")
    d.text((W - 40, H + 50), f"{i + 1} / {len(rig.STEPS)}", font=font(28, MEDIUM), fill=SOFT, anchor="rm")
    note, size = step["note"][k], 29
    while d.textlength(note, font=font(size, MEDIUM)) > W - 80:
        size -= 1
    d.text((40, H + 102), note, font=font(size, MEDIUM), fill=SOFT, anchor="lm")
    return n, out


def raw(row, folder, lang):
    return frame(row, folder, lang)[1].tobytes()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--lang", choices=("en", "pl"), default="en")
    p.add_argument("--frames")
    a = p.parse_args()
    rows = {}
    for log in sorted(a.folder.glob("labels_*.jsonl")):
        for line in log.read_text().splitlines():
            r = json.loads(line)
            rows[r["n"]] = r
    if a.frames:
        for n in map(int, a.frames.split(",")):
            frame(rows[n], a.folder, a.lang)[1].save(a.out / f"{a.lang}_{n:05d}.png")
        return
    total = round(rig.TOTAL * FPS)
    missing = [n for n in range(total) if n not in rows or not (a.folder / f"{n:05d}.png").is_file()]
    if missing:
        raise SystemExit(f"{len(missing)} frames missing, first {missing[0]}")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H + BAND}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "slow", "-crf", "27", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(a.out)], stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for data in pool.imap(partial(raw, folder=a.folder, lang=a.lang), (rows[n] for n in range(total)), chunksize=8):
            ff.stdin.write(data)
    ff.stdin.close()
    if ff.wait():
        raise SystemExit("ffmpeg failed")


if __name__ == "__main__":
    main()
