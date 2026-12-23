"""Baut version-2 und version-3: setzt die gemeinsamen Teile (Warenkorb, Anfrage, Termine, Zeiten) in die Vorlagen ein.
   python3 tools/build_versions.py"""
import pathlib, re
R = pathlib.Path(__file__).resolve().parent.parent
v1 = (R / "index.html").read_text()

def block(start, end):
    a = v1.index(start)
    return v1[a:v1.index(end, a) + len(end)]

TEILE = {
    "KORB": block('<dialog class="korb"', "</dialog>"),
    "ANFRAGE": block('<form class="anfrage"', "</form>"),
    "ZEITEN": block('<table class="zeiten">', "</table>"),
}
for n in ("2", "3"):
    html = (R / f"tools/vorlage-{n}.html").read_text()
    for name, teil in TEILE.items():
        html = html.replace("{{%s}}" % name, teil)
    assert "{{" not in html
    (R / f"version-{n}/index.html").write_text(html)
