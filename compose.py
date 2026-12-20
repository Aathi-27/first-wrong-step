"""Build the demo video from real captures of the running app.

    python3 compose.py

The screens are headless Chrome captures of server.py; the terminal frame shows
the actual stdout of eval.py.
"""

from __future__ import annotations

import os
import subprocess
import textwrap

from PIL import Image, ImageDraw, ImageFont

W, H = 1600, 900
BG = (13, 16, 23)
INK = (232, 237, 245)
DIM = (139, 151, 168)
ACCENT = (139, 124, 246)
RED = (229, 72, 77)
GREEN = (63, 185, 80)
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

OUT = os.path.dirname(os.path.abspath(__file__))
FRAMES = "/tmp/fws_frames"


def f(size, bold=False):
    return ImageFont.truetype(FONT_B if bold else FONT, size)


def _fit(d, text, size, bold, max_w):
    while size > 15:
        font = f(size, bold)
        if d.textlength(text, font=font) <= max_w:
            return font
        size -= 1
    return f(size, bold)


def canvas():
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W - 1, H - 1], outline=(30, 37, 48))
    return im, d


def caption(im, d, line1, line2=""):
    d.rectangle([0, H - 150, W, H], fill=(10, 13, 18))
    d.line([0, H - 150, W, H - 150], fill=(35, 42, 54), width=1)
    d.text((70, H - 122), line1, font=_fit(d, line1, 31, True, W - 140), fill=INK)
    if line2:
        d.text((70, H - 74), line2, font=_fit(d, line2, 22, False, W - 140), fill=DIM)


def paste_shot(im, path, crop=None, max_h=700, top=34):
    shot = Image.open(path).convert("RGB")
    if crop:
        shot = shot.crop(crop)
    scale = min((W - 140) / shot.width, max_h / shot.height)
    shot = shot.resize((int(shot.width * scale), int(shot.height * scale)), Image.LANCZOS)
    x = (W - shot.width) // 2
    im.paste(shot, (x, top))
    d = ImageDraw.Draw(im)
    d.rectangle([x - 1, top - 1, x + shot.width, top + shot.height], outline=(45, 53, 66))


def title_card():
    im, d = canvas()
    d.text((110, 290), "first wrong step", font=f(78, True), fill=INK)
    d.text((110, 396), "A mark says a student is wrong. This says which move was wrong.",
           font=f(30), fill=ACCENT)
    d.text((110, 460), "ConstructEd 2026", font=f(26), fill=DIM)
    return im


def terminal_frame(text, line1, line2=""):
    im, d = canvas()
    d.rounded_rectangle([70, 40, W - 70, 740], radius=12, fill=(9, 12, 17), outline=(40, 47, 59))
    d.rounded_rectangle([70, 40, W - 70, 78], radius=12, fill=(21, 26, 35))
    for i, c in enumerate([(229, 72, 77), (224, 160, 58), (63, 185, 80)]):
        d.ellipse([92 + i * 22, 52, 104 + i * 22, 64], fill=c)
    d.text((170, 51), "first wrong step", font=f(17), fill=DIM)
    mono = ImageFont.truetype(MONO, 19)
    y = 102
    for raw in text.splitlines():
        for line in textwrap.wrap(raw, 100) or [""]:
            d.text((104, y), line, font=mono, fill=INK)
            y += 26
            if y > 700:
                break
        if y > 700:
            break
    caption(im, d, line1, line2)
    return im


def main():
    os.makedirs(FRAMES, exist_ok=True)
    shots = "/tmp/fws"
    frames = []

    def save(im, name):
        path = os.path.join(FRAMES, name)
        im.save(path)
        frames.append(path)

    save(title_card(), "00_title.png")

    im, d = canvas()
    paste_shot(im, os.path.join(shots, "m2.png"), crop=(0, 0, 1600, 900), max_h=690)
    caption(im, d, "5x + 4 = 19. The student writes 5x = 19 + 4.",
            "Every step is checked for the same solution set, exactly, in fractions.")
    save(im, "01_moved.png")

    im, d = canvas()
    paste_shot(im, os.path.join(shots, "m2.png"), crop=(560, 60, 1600, 700), max_h=660)
    caption(im, d, "Step 2 is named: the term crossed the equals sign and kept its sign",
            "Before this step x = 3. After it x = 23/5. The tool shows both.")
    save(im, "02_card.png")

    im, d = canvas()
    paste_shot(im, os.path.join(shots, "r1.png"), crop=(0, 0, 1600, 760), max_h=680)
    caption(im, d, "x^2 = 3x, then x = 3: a root was divided away",
            "The rule is the wrong move itself, so the diagnosis can be checked by reading it.")
    save(im, "03_root.png")

    im, d = canvas()
    paste_shot(im, os.path.join(shots, "c2.png"), crop=(0, 0, 1600, 760), max_h=680)
    caption(im, d, "Correct work is left alone",
            "Ten correct traces in the set, none flagged.")
    save(im, "04_correct.png")

    with open("/tmp/fws_eval.txt", encoding="utf-8") as fh:
        ev = fh.read().strip()
    save(terminal_frame(ev, "Measured on the labelled set",
                        "python3 eval.py - 38 traces, every one labelled with the move that broke it."),
         "05_eval.png")

    im, d = canvas()
    paste_shot(im, os.path.join(shots, "metrics.png"), crop=(0, 0, 1600, 780), max_h=650)
    caption(im, d, "28 of 28 first wrong steps found, 28 of 28 named, 0 of 10 correct traces flagged",
            "Ten misconceptions, three or four traces each. Small, and every rule has to answer for it.")
    save(im, "06_metrics.png")

    im, d = canvas()
    d.text((110, 250), "It gives the student the next thing to try.", font=f(44, True), fill=INK)
    d.text((110, 330), "python3 server.py      demo at 127.0.0.1:8766", font=ImageFont.truetype(MONO, 28), fill=ACCENT)
    d.text((110, 380), "python3 tests.py       22 tests, the labelled set included", font=ImageFont.truetype(MONO, 28), fill=DIM)
    d.text((110, 470), "No model at runtime. Each rule is a wrong move you can read.", font=f(25), fill=DIM)
    save(im, "07_close.png")

    per, fade = 6.0, 0.6
    inputs = []
    for p in frames:
        inputs += ["-loop", "1", "-t", str(per), "-i", p]
    filt = [f"[{i}:v]scale=1600:900,format=yuv420p,setsar=1[v{i}]" for i in range(len(frames))]
    last, offset = "v0", per - fade
    for i in range(1, len(frames)):
        out = f"x{i}"
        filt.append(f"[{last}][v{i}]xfade=transition=fade:duration={fade}:offset={offset:.2f}[{out}]")
        last, offset = out, offset + per - fade
    silent = ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
    cmd = ["ffmpeg", "-y", *inputs, *silent, "-filter_complex", ";".join(filt),
           "-map", f"[{last}]", "-map", str(len(frames)),
           "-c:v", "libx264", "-profile:v", "high", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "30",
           "-c:a", "aac", "-b:a", "96k", "-shortest", "-movflags", "+faststart",
           os.path.join(OUT, "demo.mp4")]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    print("wrote", os.path.join(OUT, "demo.mp4"))


if __name__ == "__main__":
    main()
