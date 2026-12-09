"""Entscheidungslogik: Welche Solltemperatur soll ein Raum jetzt haben?

Alles hier ist reine Rechnung ohne Netzwerk, damit es sich testen lässt.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from datetime import datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

WOCHENTAGE = ["mo", "di", "mi", "do", "fr", "sa", "so"]
TADO_MIN, TADO_MAX = 5.0, 25.0


@dataclass
class Raum:
    komfort: float = 21.0
    nacht: float = 18.0
    abwesend: float = 17.0
    perioden: dict | None = None  # eigener Zeitplan, sonst der allgemeine


@dataclass
class Einstellungen:
    zeitzone: ZoneInfo
    # Komfortzeiten je Wochentag (0 = Montag): Liste von (Beginn, Ende)
    perioden: dict[int, list[tuple[time, time]]]
    standard: Raum
    raeume: dict[str, Raum] = field(default_factory=dict)
    # Wetterkompensation: (Außentemperatur, Zuschlag °C), dazwischen linear
    kompensation: list[tuple[float, float]] = field(default_factory=lambda: [(-10, 1.0), (0, 0.5), (5, 0.3), (12, 0.0)])
    frostschutz: float = 12.0
    max_vorheizen_h: float = 3.0
    intervall_min: int = 30
    vorhersage: bool = True
    rueckkehr_lernen: bool = True
    nicht_steuern: list[str] = field(default_factory=list)

    def raum(self, name: str) -> Raum:
        return self.raeume.get(name, self.standard)


def _perioden(roh: dict) -> dict[int, list[tuple[time, time]]]:
    perioden = {}
    for tag in range(7):
        r = roh.get(WOCHENTAGE[tag]) or roh.get("werktags" if tag < 5 else "wochenende") or [["06:00", "22:30"]]
        perioden[tag] = sorted((_zeit(a), _zeit(b)) for a, b in r)
    return perioden


def _raum(werte: dict) -> Raum:
    werte = dict(werte)
    zp = werte.pop("zeitplan", None)
    return Raum(**werte, perioden=_perioden(zp) if zp else None)


def _zeit(s: str) -> time:
    if s == "24:00":
        return time(23, 59, 59)
    h, m = s.split(":")
    return time(int(h), int(m))


def lade_einstellungen(pfad: Path) -> Einstellungen:
    d = tomllib.loads(Path(pfad).read_text(encoding="utf-8"))
    perioden = _perioden(d.get("zeitplan", {}))

    r = d.get("raeume", {})
    std_roh = r.get("standard", {})
    standard = _raum(std_roh)
    raeume = {name: _raum({**std_roh, **werte}) for name, werte in r.items() if name != "standard"}

    w = d.get("wetter", {})
    a = d.get("allgemein", {})
    e = Einstellungen(
        zeitzone=ZoneInfo(a.get("zeitzone", "Europe/Berlin")),
        perioden=perioden,
        standard=standard,
        raeume=raeume,
        frostschutz=a.get("frostschutz", 12.0),
        max_vorheizen_h=a.get("max_vorheizen_stunden", 3.0),
        intervall_min=a.get("intervall_minuten", 30),
        rueckkehr_lernen=a.get("rueckkehr_lernen", True),
        nicht_steuern=a.get("nicht_steuern", []),
        vorhersage=w.get("vorhersage_nutzen", True),
    )
    if "kompensation" in w:
        e.kompensation = sorted((float(x), float(y)) for x, y in w["kompensation"])
    return e


# --------------------------------------------------------------------- Helfer
def interpoliere(kurve: list[tuple[float, float]], x: float) -> float:
    if x <= kurve[0][0]:
        return kurve[0][1]
    for (x0, y0), (x1, y1) in zip(kurve, kurve[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return kurve[-1][1]


def in_komfortzeit(jetzt: datetime, perioden) -> bool:
    t = jetzt.time()
    return any(a <= t < b for a, b in perioden[jetzt.weekday()])


def naechster_komfortbeginn(jetzt: datetime, perioden) -> datetime | None:
    for versatz in range(8):
        tag = (jetzt + timedelta(days=versatz)).date()
        for a, _ in perioden[tag.weekday()]:
            beginn = datetime.combine(tag, a, tzinfo=jetzt.tzinfo)
            if beginn > jetzt:
                return beginn
    return None


def vorlaufzeit(innen: float | None, ziel: float, rate_c_pro_h: float, marge: float, max_h: float) -> timedelta:
    """Wie lange vorher muss geheizt werden, damit der Raum pünktlich warm ist?"""
    if innen is None:
        return timedelta(hours=min(1.0, max_h))
    delta = ziel - innen
    if delta <= 0:
        return timedelta(0)
    stunden = delta / max(rate_c_pro_h, 0.1) * marge
    return timedelta(hours=min(stunden, max_h))


@dataclass
class Entscheidung:
    ziel: float
    grund: str


def entscheide(
    jetzt: datetime,
    anwesenheit: str,
    innen: float | None,
    aussen: float | None,
    raum: Raum,
    e: Einstellungen,
    rate: float = 1.0,
    marge: float = 1.0,
    rueckkehr: datetime | None = None,
) -> Entscheidung:
    zuschlag = interpoliere(e.kompensation, aussen) if aussen is not None else 0.0
    komfort = raum.komfort + zuschlag
    perioden = raum.perioden or e.perioden
    wetter_txt = f" ({zuschlag:+.1f} wegen {aussen:.0f}°C draußen)" if abs(zuschlag) >= 0.05 and aussen is not None else ""

    if anwesenheit == "AWAY":
        if rueckkehr is not None:
            vorlauf = vorlaufzeit(innen, komfort, rate, marge, e.max_vorheizen_h)
            if rueckkehr - vorlauf <= jetzt <= rueckkehr + timedelta(hours=2):
                ziel = komfort if in_komfortzeit(rueckkehr, perioden) else raum.nacht
                return _fertig(ziel, f"Vorheizen – ihr kommt meist gegen {rueckkehr:%H:%M} heim", e)
        return _fertig(raum.abwesend, "niemand zuhause", e)

    if in_komfortzeit(jetzt, perioden):
        return _fertig(komfort, "Komfortzeit" + wetter_txt, e)

    beginn = naechster_komfortbeginn(jetzt, perioden)
    if beginn is not None:
        vorlauf = vorlaufzeit(innen, komfort, rate, marge, e.max_vorheizen_h)
        if beginn - jetzt <= vorlauf:
            minuten = int(vorlauf.total_seconds() // 60)
            return _fertig(komfort, f"Vorheizen ({minuten} min) für Komfort ab {beginn:%H:%M}" + wetter_txt, e)
    return _fertig(raum.nacht, "Absenkung", e)


def _fertig(ziel: float, grund: str, e: Einstellungen) -> Entscheidung:
    ziel = min(max(ziel, e.frostschutz, TADO_MIN), TADO_MAX)
    return Entscheidung(round(ziel, 1), grund)
