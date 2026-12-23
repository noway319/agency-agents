"""Erzeugt Web-Bilder und Logo aus den Originalfotos.  python3 build_images.py <originale> <assets/img>"""
import sys
from PIL import Image, ImageOps
src, out = sys.argv[1], sys.argv[2]
PICS = {  # Ziel: (Original, max. Kante)
    "flaschenwand": ("Vinothek", 1600), "gewoelbe": ("IMG_5610", 1600), "gewoelbe-gedeckt": ("L1040447", 1200),
    "planwagen": ("IMG_8159", 1600), "wagen": ("IMG_5605", 1400), "glas": ("IMG_5250", 900),
    "einschenken": ("IMG_7519", 1600), "weinberge": ("Weinberge", 1200), "lese-wagen": ("Bild_Traubenwagen", 1400),
    "lese-hand": ("IMG_6620", 1000), "reben": ("IMG_6443", 1100), "trauben-ernte": ("IMG_1238", 1400),
    "restaurant": ("cache_5275283_1", 600),
}
for name, (orig, edge) in PICS.items():
    im = ImageOps.exif_transpose(Image.open(f"{src}/{orig}.jpg")).convert("RGB")
    im.thumbnail((edge, edge), Image.LANCZOS)
    im.save(f"{out}/{name}.webp", quality=80, method=6)
# Logo freistellen: Helligkeit wird zur Deckkraft
g = Image.open(f"{src}/Logo_Kopie.jpg").convert("RGBA")
bg = Image.new("RGBA", g.size, "white"); bg.alpha_composite(g)
alpha = ImageOps.invert(bg.convert("L")).point(lambda v: 0 if v < 12 else min(255, int(v * 1.1)))
for name, col in (("logo-dunkel", (31, 15, 12)), ("logo-hell", (246, 246, 241))):
    l = Image.new("RGBA", g.size, col + (0,)); l.putalpha(alpha)
    l.crop(alpha.getbbox()).save(f"{out}/{name}.png")
