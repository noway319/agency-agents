"""QR-Codes für die Quicklinks.  pip install qrcode pillow && python3 tools/build_qr.py [Basis-URL]"""
import sys, pathlib, qrcode
base = (sys.argv[1] if len(sys.argv) > 1 else "https://www.weingut-bruecke-ohl.de").rstrip("/")
out = pathlib.Path(__file__).resolve().parent.parent / "assets/qr"
for name, path in {"startseite": "/", "alle-links": "/links.html", "weinzeit": "/#weinzeit", "shop": "/#shop",
                   "weinprobe": "/#anfrage", "keller": "/#keller", "termine": "/#termine"}.items():
    q = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_Q, box_size=20, border=4)
    q.add_data(base + path); q.make(fit=True)
    q.make_image(fill_color="#1f0f0c", back_color="white").save(out / f"{name}.png")
    print(name, base + path)
