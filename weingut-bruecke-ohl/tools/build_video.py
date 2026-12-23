"""Baut die Wein-Zeit-Filme aus echten Fotos.  python3 build_video.py <assets>"""
import subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
A = sys.argv[1]
FPS, HOLD, FADE = 30, 3.2, 0.7
SHOTS = [  # Bild, Fokus x, Fokus y, Text im Reel
    ("flaschenwand", .50, .45, "Wein-Zeit in Groß-Umstadt"),
    ("einschenken", .42, .50, "Alle Weine im offenen Ausschank"),
    ("gewoelbe", .52, .50, "Gewölbekeller für 50 Gäste"),
    ("planwagen", .45, .55, "Mit dem Planwagen in die Reben"),
    ("glas", .50, .45, "Probiert, wo er wächst"),
    ("weinberge", .50, .55, "Drei Lagen, 8,8 Hektar"),
    ("lese-wagen", .48, .50, "Familienbetrieb seit 1903"),
]

def shot(img, fx, fy, t, W, H, zoom_in):
    z = 1.0 + 0.12 * (t if zoom_in else 1 - t)
    s = max(W / img.width, H / img.height) * z
    cw, ch = W / s, H / s
    x = min(max(fx * img.width - cw / 2, 0), img.width - cw)
    y = min(max(fy * img.height - ch / 2, 0), img.height - ch)
    return img.resize((W, H), Image.BICUBIC, box=(x, y, x + cw, y + ch))

def render(name, W, H, text):
    imgs = [Image.open(f"{A}/img/{s[0]}.webp").convert("RGB") for s in SHOTS]
    n, step = len(SHOTS), HOLD
    frames = int(n * step * FPS)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-crf", "26" if not text else "22", "-preset", "slow", "-movflags", "+faststart", f"{A}/video/{name}.mp4"], stdin=subprocess.PIPE)
    if text:
        font = ImageFont.truetype(f"{A}/fonts/bodoni.woff2", 66)
        small = ImageFont.truetype(f"{A}/fonts/instrument.woff2", 36)
        logo = Image.open(f"{A}/img/logo-hell.png"); logo.thumbnail((520, 300))
        shade = Image.new("L", (1, H))
        for y in range(H):
            shade.putpixel((0, y), int(max(0, (y - H * .55) / (H * .45)) * 225 + max(0, 1 - y / (H * .28)) * 170))
        shade = shade.resize((W, H))
        black = Image.new("RGB", (W, H), (20, 9, 7))
    for f in range(frames):
        time = f / FPS
        i = int(time // step) % n
        local = time - int(time // step) * step
        fr = shot(imgs[i], SHOTS[i][1], SHOTS[i][2], (local + FADE) / (step + FADE), W, H, i % 2 == 0)
        if local > step - FADE:  # Überblendung, auch vom letzten zum ersten Bild (nahtlose Schleife)
            j = (i + 1) % n
            a = (local - (step - FADE)) / FADE
            nxt = shot(imgs[j], SHOTS[j][1], SHOTS[j][2], (local - step + FADE) / (step + FADE), W, H, j % 2 == 0)
            fr = Image.blend(fr, nxt, a)
        if text:
            fr.paste(black, (0, 0), shade)
            if i != 0:  # erstes Bild zeigt das Leuchtlogo selbst
                fr.paste(logo, ((W - logo.width) // 2, 110), logo)
            d = ImageDraw.Draw(fr)
            cap = SHOTS[i][3]
            words, lines = cap.split(), [""]
            for w in words:
                if d.textlength((lines[-1] + " " + w).strip(), font=font) > W - 160: lines.append(w)
                else: lines[-1] = (lines[-1] + " " + w).strip()
            for k, ln in enumerate(lines):
                d.text((W / 2, H - 440 + k * 84), ln, font=font, fill=(246, 246, 241), anchor="mm")
            d.text((W / 2, H - 200), "Georg-August-Zinn-Straße 23, Groß-Umstadt", font=small, fill=(240, 176, 74), anchor="mm")
        ff.stdin.write(fr.tobytes())
    ff.stdin.close()
    if ff.wait(): raise SystemExit("ffmpeg fehlgeschlagen")

render("weinzeit-web", 720, 900, False)
render("weinzeit-reel", 1080, 1920, True)
