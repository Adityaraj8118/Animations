"""
Sakura Growth Animation — Python recreation of the uploaded reference.

Install:
    pip install pillow numpy opencv-python

Run:
    python sakura_animation.py
    python sakura_animation.py --audio music.mp3
    python sakura_animation.py --output sakura.mp4 --audio music.mp3

Creates a 9:16, 720x1280, 30 FPS MP4.
The soundtrack is optional; pass your downloaded music with --audio.
"""
import argparse
import math
import random
import subprocess
import tempfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 720, 1280
FPS = 30
DURATION = 16.0
SEED = 24
random.seed(SEED)
rng = np.random.default_rng(SEED)


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def smooth(a, b, x):
    t = clamp((x - a) / (b - a))
    return t * t * (3 - 2 * t)


def mix(c1, c2, t):
    t = clamp(t)
    return tuple(int(c1[i] * (1 - t) + c2[i] * t) for i in range(3))


def make_tree():
    """Create a deterministic branching tree and blossom locations."""
    branches = []
    tips = []

    def grow(x, y, angle, length, depth, width):
        # Slightly curved branch, split into two line segments.
        bend = random.uniform(-0.10, 0.10)
        a1 = angle + bend
        mx = x + math.sin(a1) * length * 0.52
        my = y - math.cos(a1) * length * 0.52
        ex = x + math.sin(angle + bend * 1.5) * length
        ey = y - math.cos(angle + bend * 1.5) * length
        branches.append((x, y, mx, my, ex, ey, width, depth))
        if depth <= 0 or length < 8:
            tips.append((ex, ey))
            return
        # Main fork, with small asymmetry for a natural silhouette.
        spread = random.uniform(0.32, 0.57)
        grow(ex, ey, angle - spread, length * random.uniform(0.68, 0.78),
             depth - 1, max(1.0, width * 0.70))
        grow(ex, ey, angle + spread * random.uniform(0.85, 1.18),
             length * random.uniform(0.66, 0.77), depth - 1,
             max(1.0, width * 0.68))
        if depth >= 4 and random.random() < 0.55:
            grow(mx, my, angle + random.uniform(-0.22, 0.22),
                 length * 0.52, depth - 2, max(1.0, width * 0.48))

    grow(360, 1000, 0.0, 290, 8, 24)
    # A few low side limbs make the tree less geometrically symmetrical.
    grow(360, 885, -0.90, 170, 5, 10)
    grow(360, 885, 0.92, 165, 5, 10)
    return branches, tips


BRANCHES, TIPS = make_tree()

# Stable blossom positions around branch tips and along the upper canopy.
BLOOMS = []
for tx, ty in TIPS:
    for _ in range(random.randint(5, 11)):
        BLOOMS.append((tx + random.gauss(0, 28),
                       ty + random.gauss(0, 22),
                       random.uniform(2.0, 5.8)))
for _ in range(600):
    # Fill the canopy volume, weighted toward the top and outer edges.
    x = random.gauss(360, 112)
    y = random.gauss(535, 105)
    if 175 < x < 545 and 315 < y < 770:
        BLOOMS.append((x, y, random.uniform(1.5, 4.2)))

GREEN_PARTICLES = [
    (random.uniform(185, 535), random.uniform(450, 980),
     random.uniform(1.0, 3.4), random.uniform(0, math.tau))
    for _ in range(1500)
]
FALLING = [
    (random.uniform(190, 530), random.uniform(350, 780),
     random.uniform(0.6, 1.8), random.uniform(0, math.tau))
    for _ in range(180)
]


def glow_dot(layer, x, y, radius, color, alpha=220):
    d = ImageDraw.Draw(layer, "RGBA")
    r = max(1, radius)
    d.ellipse((x-r, y-r, x+r, y+r), fill=(*color, alpha))


def draw_background(base, t):
    d = ImageDraw.Draw(base, "RGBA")
    # Deep black with a very subtle floor/horizon.
    d.rectangle((0, 0, W, H), fill=(1, 2, 5, 255))
    d.ellipse((-210, 900, 930, 1390), fill=(19, 17, 22, 255))
    d.ellipse((-160, 1030, 880, 1450), fill=(9, 9, 13, 255))
    # Sparse distant stars / dust.
    for i in range(85):
        x = (i * 97 + 31) % W
        y = (i * 173 + 71) % 920
        a = int(25 + 25 * (0.5 + 0.5 * math.sin(t * 1.4 + i)))
        d.ellipse((x, y, x+1, y+1), fill=(180, 190, 210, a))


def render_frame(t):
    base = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    draw_background(base, t)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sharp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow, "RGBA")
    sd = ImageDraw.Draw(sharp, "RGBA")

    green_phase = 1.0 - smooth(6.0, 10.4, t)
    tree_reveal = smooth(1.0, 4.4, t)
    bloom_reveal = smooth(8.4, 11.8, t)
    zoom = 1.0 + 0.075 * smooth(11.0, 16.0, t)

    # Ground ring: bright green during formation, then fades away.
    ring_alpha = int(220 * (1.0 - smooth(5.0, 7.2, t)))
    if ring_alpha > 0:
        gd.ellipse((210, 955, 510, 1005), outline=(65, 255, 135, ring_alpha), width=5)
        sd.ellipse((210, 955, 510, 1005), outline=(115, 255, 170, ring_alpha), width=2)

    # Green energy collecting at the base.
    if t < 6.8:
        energy = smooth(0.25, 1.4, t) * (1.0 - smooth(5.4, 6.8, t))
        for i in range(330):
            a = i * 2.399 + t * 2.0
            r = random.Random(i).uniform(12, 150)
            x = 360 + math.cos(a) * r
            y = 977 + math.sin(a) * r * 0.12
            y -= energy * random.Random(i+900).uniform(0, 45)
            rr = random.Random(i+70).uniform(1, 3.3)
            glow_dot(glow, x, y, rr*3, (25, 255, 105), int(85*energy))
            glow_dot(sharp, x, y, rr, (150, 255, 185), int(230*energy))

    # Tree branches appear progressively; green first, then natural wood.
    wood_t = smooth(6.0, 9.5, t)
    for x1, y1, mx, my, x2, y2, width, depth in BRANCHES:
        # Branches are revealed from base outward in a staggered fashion.
        reveal = clamp((tree_reveal - (8-depth)*0.055) / 0.78)
        if reveal <= 0:
            continue
        endx = x1 + (x2-x1)*reveal
        endy = y1 + (y2-y1)*reveal
        midx = x1 + (mx-x1)*min(1, reveal*1.7)
        midy = y1 + (my-y1)*min(1, reveal*1.7)
        brown = mix((85, 255, 145), (92, 62, 48), wood_t)
        bright = mix((145, 255, 185), (154, 111, 82), wood_t)
        alpha = int(255 * reveal)
        sw = max(1, int(width * (0.65 + 0.35*reveal)))
        gd.line((x1, y1, midx, midy, endx, endy),
                fill=(*brown, int(110*alpha/255)), width=sw+8, joint="curve")
        sd.line((x1, y1, midx, midy, endx, endy),
                fill=(*bright, alpha), width=sw, joint="curve")

    # Green particle canopy and pink blossom canopy.
    for i, (x, y, r, phase) in enumerate(GREEN_PARTICLES):
        twinkle = 0.55 + 0.45 * math.sin(t*5 + phase)
        a = int(210 * green_phase * tree_reveal * twinkle)
        if a > 3:
            px = x + math.sin(t*1.3 + phase)*4
            py = y + math.cos(t*1.7 + phase)*3
            glow_dot(glow, px, py, r*3, (30, 255, 125), int(a*0.38))
            glow_dot(sharp, px, py, r, (135, 255, 175), a)

    # Blossom clusters: tiny pink petals, with a soft luminous halo.
    for i, (x, y, r) in enumerate(BLOOMS):
        pulse = 0.78 + 0.22*math.sin(t*2.4 + i*0.17)
        a = int(245 * bloom_reveal * pulse)
        if a <= 2:
            continue
        # Green glow gives way to pink blossoms during the transition.
        col = mix((95, 255, 145), (255, 145, 195), bloom_reveal)
        px = x + math.sin(t*0.65 + i)*1.8
        py = y + math.cos(t*0.8 + i*0.7)*1.5
        glow_dot(glow, px, py, r*4.5, col, int(a*0.30))
        # Five small petal-like circles form each blossom.
        for k in range(5):
            ang = k * math.tau/5 + i*0.31
            ox, oy = math.cos(ang)*r*1.15, math.sin(ang)*r*0.9
            glow_dot(sharp, px+ox, py+oy, max(1, r*0.62),
                     (255, 190, 220), a)
        glow_dot(sharp, px, py, max(1, r*0.35), (255, 240, 245), a)

    # Falling petals in the final stage.
    if t > 10:
        fd = ImageDraw.Draw(sharp, "RGBA")
        for i, (x, y, speed, phase) in enumerate(FALLING):
            age = (t - 10) * speed
            px = x + math.sin(age*1.8 + phase)*35
            py = (y + age*58) % 1060
            a = int(190 * bloom_reveal)
            fd.ellipse((px-2, py-4, px+2, py+4), fill=(255, 165, 205, a))

    # Small stones around the base, visible as the green energy fades.
    stone_alpha = int(255 * smooth(5.4, 8.0, t))
    stone_d = ImageDraw.Draw(sharp, "RGBA")
    for i in range(13):
        x = 255 + i*17 + math.sin(i*4)*10
        y = 1004 + math.cos(i*2.1)*9
        rx = 7 + (i*3 % 7)
        ry = 5 + (i*5 % 5)
        stone_d.ellipse((x-rx, y-ry, x+rx, y+ry),
                        fill=(105, 99, 102, stone_alpha),
                        outline=(170, 157, 158, stone_alpha))

    # Composite bloom / energy glow.
    glow = glow.filter(ImageFilter.GaussianBlur(17))
    base = Image.alpha_composite(base, glow)
    base = Image.alpha_composite(base, sharp)

    # Gentle final zoom, centered on the tree.
    if zoom > 1.001:
        nw, nh = int(W/zoom), int(H/zoom)
        left = (W-nw)//2
        top = max(0, int((H-nh)*0.58))
        crop = base.crop((left, top, left+nw, top+nh))
        base = crop.resize((W, H), Image.Resampling.LANCZOS)

    return base.convert("RGB")


def main():
    parser = argparse.ArgumentParser(description="Render a glowing Sakura tree growth animation.")
    parser.add_argument("--output", default="sakura_animation.mp4")
    parser.add_argument("--audio", default=None, help="Optional MP3/WAV/AAC soundtrack.")
    parser.add_argument("--duration", type=float, default=DURATION)
    parser.add_argument("--fps", type=int, default=FPS)
    args = parser.parse_args()

    out = Path(args.output).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    temp_video = out.with_name(out.stem + "_silent.mp4")
    writer = cv2.VideoWriter(str(temp_video), cv2.VideoWriter_fourcc(*"mp4v"),
                             args.fps, (W, H))
    if not writer.isOpened():
        raise RuntimeError("Could not open video writer. Check OpenCV installation.")

    total = int(args.duration * args.fps)
    try:
        for frame_no in range(total):
            t = frame_no / args.fps
            frame = np.asarray(render_frame(t))
            writer.write(cv2.cvtColor(frame, cv2.COLOR_RGB2BGR))
            if frame_no % args.fps == 0:
                print(f"Rendering: {t:05.1f}s / {args.duration:.1f}s")
    finally:
        writer.release()

    if args.audio:
        # Mux the user's own downloaded soundtrack; trim it to the video duration.
        cmd = [
            "ffmpeg", "-y", "-i", str(temp_video), "-i", str(Path(args.audio).resolve()),
            "-map", "0:v:0", "-map", "1:a:0", "-c:v", "libx264",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest",
            "-movflags", "+faststart", str(out)
        ]
        subprocess.run(cmd, check=True)
        temp_video.unlink(missing_ok=True)
    else:
        # Re-encode to broadly compatible H.264 MP4.
        cmd = ["ffmpeg", "-y", "-i", str(temp_video), "-c:v", "libx264",
               "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)]
        subprocess.run(cmd, check=True)
        temp_video.unlink(missing_ok=True)

    print(f"Done: {out}")


if __name__ == "__main__":
    main()
