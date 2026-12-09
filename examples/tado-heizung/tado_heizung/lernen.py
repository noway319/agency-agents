"""Tägliches Lernen aus den Daten des Vortags.

1. Aufheizrate je Raum: Aus dem tado-Tagesbericht wird gemessen, wie schnell
   ein Raum nach einer Sollwerterhöhung warm wurde – und bei welcher
   Außentemperatur. Daraus entsteht pro Raum ein Modell
   `rate = a + b * außen` (°C pro Stunde).
2. Pünktlichkeit: Aus dem eigenen Protokoll wird geprüft, ob der Raum zu
   Beginn der Komfortzeit wirklich warm war. Wenn nicht, wird die
   Sicherheitsmarge für das Vorheizen erhöht, sonst langsam gesenkt.
3. Rückkehrzeit: Aus dem Protokoll wird je Wochentag gelernt, wann ihr
   normalerweise heimkommt, damit vorher schon geheizt werden kann.
"""

from __future__ import annotations

import statistics
from datetime import date, datetime, timedelta

STANDARD_RATE = 1.0  # °C/h, solange noch nichts gelernt wurde
MAX_PROBEN = 60
MARGE_MIN, MARGE_MAX = 0.8, 2.5


def _ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


# ---------------------------------------------------------------- Aufheizrate
def aufheizproben(bericht: dict) -> list[dict]:
    """Findet Aufheizphasen im tado-Tagesbericht und misst deren Geschwindigkeit."""
    punkte = sorted(
        (_ts(p["timestamp"]), p["value"]["celsius"])
        for p in bericht.get("measuredData", {}).get("insideTemperature", {}).get("dataPoints", [])
        if p.get("value") and p["value"].get("celsius") is not None
    )
    wetter = [
        (_ts(i["from"]), _ts(i["to"]), i["value"]["temperature"]["celsius"])
        for i in bericht.get("weather", {}).get("condition", {}).get("dataIntervals", [])
        if (i.get("value") or {}).get("temperature")
    ]
    proben = []
    for iv in bericht.get("settings", {}).get("dataIntervals", []):
        wert = iv.get("value") or {}
        if wert.get("power") != "ON" or not wert.get("temperature"):
            continue
        soll = wert["temperature"]["celsius"]
        von, bis = _ts(iv["from"]), _ts(iv["to"])
        abschnitt = [(t, c) for t, c in punkte if von <= t <= bis]
        if len(abschnitt) < 3:
            continue
        t0, c0 = abschnitt[0]
        if soll - c0 < 0.8:  # kein echtes Aufheizen, nur Halten
            continue
        erreicht = next(((t, c) for t, c in abschnitt if c >= soll - 0.2), None)
        t1, c1 = erreicht or abschnitt[-1]
        stunden = (t1 - t0).total_seconds() / 3600
        anstieg = c1 - c0
        if stunden < 0.25 or anstieg <= 0:
            continue
        aussen = [c for a, b, c in wetter if a < t1 and b > t0]
        proben.append(
            {
                "zeit": t0.isoformat(),
                "rate": round(anstieg / stunden, 3),
                "aussen": round(statistics.mean(aussen), 1) if aussen else None,
            }
        )
    return proben


def modell_anpassen(proben: list[dict]) -> dict:
    """Lineare Regression rate = a + b * außen (mit Rückfall auf den Mittelwert)."""
    if not proben:
        return {"a": STANDARD_RATE, "b": 0.0, "n": 0}
    raten = [p["rate"] for p in proben]
    mit_aussen = [(p["aussen"], p["rate"]) for p in proben if p.get("aussen") is not None]
    if len(mit_aussen) >= 5:
        xs = [x for x, _ in mit_aussen]
        if statistics.pvariance(xs) >= 1.0:
            b, a = statistics.linear_regression(xs, [y for _, y in mit_aussen])
            b = min(b, 0.1)  # je kälter, desto langsamer – nie umgekehrt stark
            return {"a": round(a, 3), "b": round(b, 4), "n": len(proben)}
    return {"a": round(statistics.median(raten), 3), "b": 0.0, "n": len(proben)}


def rate_fuer(modell: dict | None, aussen: float | None) -> float:
    if not modell:
        return STANDARD_RATE
    x = aussen if aussen is not None else 5.0
    return min(max(modell["a"] + modell["b"] * x, 0.2), 4.0)


# ---------------------------------------------------------------- Pünktlichkeit
def marge_anpassen(marge: float, eintraege: list[dict], komfortbeginne: list[datetime], intervall_min: int) -> float:
    """Eintraege: Protokollzeilen eines Raumes (zeit, innen, ziel, anwesenheit)."""
    fenster = timedelta(minutes=intervall_min + 10)
    for beginn in komfortbeginne:
        passend = [
            e
            for e in eintraege
            if beginn <= datetime.fromisoformat(e["zeit"]) <= beginn + fenster
            and e.get("anwesenheit") == "HOME"
            and e.get("innen") is not None
        ]
        if not passend:
            continue
        e = passend[0]
        if e["innen"] < e["ziel"] - 0.4:
            marge *= 1.15  # zu spät warm → früher anfangen
        elif e["innen"] >= e["ziel"] - 0.1:
            marge *= 0.97  # pünktlich → vorsichtig Energie sparen
    return round(min(max(marge, MARGE_MIN), MARGE_MAX), 3)


# ---------------------------------------------------------------- Rückkehrzeit
def rueckkehrzeiten(protokoll: list[dict], tz, tage: int = 28, heute: date | None = None) -> dict[str, str]:
    """Typische Heimkehrzeit (Median) je Wochentag aus den AWAY→HOME-Wechseln."""
    heute = heute or datetime.now(tz).date()
    grenze = heute - timedelta(days=tage)
    zustand: list[tuple[datetime, str]] = []
    gesehen = set()
    for e in protokoll:
        t = datetime.fromisoformat(e["zeit"]).astimezone(tz)
        if t.date() < grenze or e["zeit"] in gesehen or "anwesenheit" not in e:
            continue
        gesehen.add(e["zeit"])
        zustand.append((t, e["anwesenheit"]))
    zustand.sort()
    je_tag: dict[int, list[int]] = {}
    for (_, vorher), (t, nachher) in zip(zustand, zustand[1:]):
        if vorher == "AWAY" and nachher == "HOME":
            je_tag.setdefault(t.weekday(), []).append(t.hour * 60 + t.minute)
    ergebnis = {}
    for tag, minuten in je_tag.items():
        if len(minuten) >= 2:
            m = int(statistics.median(minuten))
            ergebnis[str(tag)] = f"{m // 60:02d}:{m % 60:02d}"
    return ergebnis


def erwartete_rueckkehr(jetzt: datetime, muster: dict[str, str]) -> datetime | None:
    s = muster.get(str(jetzt.weekday()))
    if not s:
        return None
    h, m = map(int, s.split(":"))
    return jetzt.replace(hour=h, minute=m, second=0, microsecond=0)
