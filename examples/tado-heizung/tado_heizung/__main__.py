"""Kommandozeile:  python -m tado_heizung <befehl>

  login               einmalig bei tado anmelden
  lauf [--trocken]    einmal messen und Räume einstellen (für cron)
  lernen              aus den Daten von gestern lernen (für cron, 1x täglich)
  schleife [--trocken]  dauerhaft laufen: regeln + nachts automatisch lernen
  status              zeigt, was das Programm gerade weiß
"""

from __future__ import annotations

import argparse
import logging
import os
import statistics
import time
from datetime import date, datetime, timedelta
from pathlib import Path

from . import api, lernen, logik
from .speicher import Speicher

log = logging.getLogger("tado_heizung")

ORDNER = Path(os.environ.get("TADO_HEIZUNG_DIR", Path.home() / ".tado-heizung"))


# ----------------------------------------------------------------- Hilfen
def _haus(client: api.TadoClient, sp: Speicher) -> int:
    z = sp.zustand
    if "home_id" not in z:
        z["home_id"] = client.ich()["homes"][0]["id"]
    if "ort" not in z:
        geo = client.zuhause(z["home_id"]).get("geolocation") or {}
        z["ort"] = {"lat": geo.get("latitude"), "lon": geo.get("longitude")}
    heute = date.today().isoformat()
    if z.get("zonen_stand", "") < (date.today() - timedelta(days=7)).isoformat() or "zonen_liste" not in z:
        z["zonen_liste"] = [
            {"id": x["id"], "name": x["name"]} for x in client.zonen(z["home_id"]) if x.get("type") == "HEATING"
        ]
        z["zonen_stand"] = heute
    return z["home_id"]


def _aussentemperatur(client: api.TadoClient, sp: Speicher, home: int, e: logik.Einstellungen):
    """Liefert (gemessen, wirksam). 'wirksam' mischt die nächsten Stunden mit ein."""
    ort = sp.zustand.get("ort") or {}
    if e.vorhersage and ort.get("lat") is not None:
        try:
            jetzt, kommend = api.vorhersage(ort["lat"], ort["lon"])
            wirksam = (jetzt + statistics.mean(kommend)) / 2 if kommend else jetzt
            return jetzt, round(wirksam, 1)
        except Exception as ex:  # Wetterdienst weg → tado fragen
            log.warning("Open-Meteo nicht erreichbar (%s), nehme tado-Wetter", ex)
    w = sp.zustand.get("wetter_cache", {})
    if not w or time.time() - w.get("t", 0) > 2 * 3600:
        c = client.wetter(home).get("outsideTemperature", {}).get("celsius")
        w = {"t": time.time(), "c": c}
        sp.zustand["wetter_cache"] = w
    return w["c"], w["c"]


def _overlay_info(st: dict):
    ov = st.get("overlay")
    if not ov:
        return None
    term = ov.get("termination") or {}
    return {
        "temp": ((ov.get("setting") or {}).get("temperature") or {}).get("celsius"),
        "timer": (term.get("typeSkillBasedApp") or term.get("type")) == "TIMER",
        "rest_s": term.get("remainingTimeInSeconds") or 0,
    }


# ----------------------------------------------------------------- Befehle
def lauf(client: api.TadoClient, sp: Speicher, e: logik.Einstellungen, trocken: bool = False) -> None:
    home = _haus(client, sp)
    jetzt = datetime.now(e.zeitzone)
    anwesenheit = client.anwesenheit(home)
    gemessen, aussen = _aussentemperatur(client, sp, home, e)
    zustaende = client.zonen_zustand(home)
    rueckkehr = lernen.erwartete_rueckkehr(jetzt, sp.zustand.get("rueckkehr", {})) if e.rueckkehr_lernen else None

    abstand_min = sp.zustand.get("naechster_abstand_min", e.intervall_min)
    dauer_s = (max(2 * abstand_min, 120) + 15) * 60

    zeile = {
        "zeit": jetzt.isoformat(timespec="seconds"),
        "anwesenheit": anwesenheit,
        "aussen": gemessen,
        "aussen_wirksam": aussen,
        "zonen": {},
    }
    print(f"{jetzt:%d.%m. %H:%M}  {'zuhause' if anwesenheit == 'HOME' else 'unterwegs'}, draußen {gemessen}°C")

    for z in sp.zustand["zonen_liste"]:
        zid, name = z["id"], z["name"]
        st = zustaende.get(str(zid), {})
        innen = ((st.get("sensorDataPoints") or {}).get("insideTemperature") or {}).get("celsius")
        info = {"innen": innen}
        zeile["zonen"][name] = info
        mem = sp.zone(zid)

        if name in e.nicht_steuern:
            info["aktion"] = "ignoriert"
            continue
        if st.get("openWindow") or st.get("openWindowDetected"):
            info["aktion"] = "Fenster offen – nichts tun"
            print(f"  {name:<16} {innen}°C  Fenster offen, lasse tado machen")
            continue

        ov = _overlay_info(st)
        unser = mem.get("unser_overlay")
        if ov and not (ov["timer"] and unser is not None and ov["temp"] is not None and abs(ov["temp"] - unser) < 0.05):
            info["aktion"] = "manuell"
            print(f"  {name:<16} {innen}°C  manuell auf {ov['temp']}°C gestellt – respektiere ich")
            continue

        rate = lernen.rate_fuer(mem.get("modell"), aussen)
        ent = logik.entscheide(jetzt, anwesenheit, innen, aussen, e.raum(name), e, rate, mem.get("marge", 1.0), rueckkehr)
        info.update(ziel=ent.ziel, grund=ent.grund)

        aktuell = ((st.get("setting") or {}).get("temperature") or {}).get("celsius")
        if ov and abs(ov["temp"] - ent.ziel) < 0.05 and ov["rest_s"] > (abstand_min + 10) * 60:
            aktion = "unverändert"
        elif not ov and aktuell is not None and abs(aktuell - ent.ziel) < 0.05:
            aktion = "passt schon (tado-Zeitplan)"
        else:
            aktion = f"setze {ent.ziel}°C" + (" (trocken)" if trocken else "")
            if not trocken:
                client.overlay_setzen(home, zid, ent.ziel, dauer_s)
                mem["unser_overlay"] = ent.ziel
        info["aktion"] = aktion
        print(f"  {name:<16} {innen}°C → {ent.ziel}°C  {ent.grund}  [{aktion}]")

    sp.protokollieren(zeile)
    sp.sichern()


def lernen_befehl(client: api.TadoClient, sp: Speicher, e: logik.Einstellungen, tag: date | None = None) -> None:
    home = _haus(client, sp)
    tag = tag or (datetime.now(e.zeitzone).date() - timedelta(days=1))
    protokoll = sp.protokoll()
    print(f"Lerne aus den Daten vom {tag:%d.%m.%Y} …")
    for z in sp.zustand["zonen_liste"]:
        zid, name = z["id"], z["name"]
        mem = sp.zone(zid)
        try:
            neu = lernen.aufheizproben(client.tagesbericht(home, zid, tag.isoformat()))
        except api.LimitErreicht:
            raise
        except api.TadoFehler as ex:
            log.warning("Tagesbericht %s: %s", name, ex)
            neu = []
        bekannt = {p["zeit"] for p in mem["proben"]}
        mem["proben"] = (mem["proben"] + [p for p in neu if p["zeit"] not in bekannt])[-lernen.MAX_PROBEN :]
        mem["modell"] = lernen.modell_anpassen(mem["proben"])

        eintraege = [
            {"zeit": p["zeit"], "anwesenheit": p["anwesenheit"], **p["zonen"][name]}
            for p in protokoll
            if name in p.get("zonen", {}) and "ziel" in p["zonen"][name]
        ]
        perioden = e.raum(name).perioden or e.perioden
        komfortbeginne = [datetime.combine(tag, t, tzinfo=e.zeitzone) for t, _ in perioden[tag.weekday()]]
        alt = mem.get("marge", 1.0)
        mem["marge"] = lernen.marge_anpassen(alt, eintraege, komfortbeginne, e.intervall_min)
        m = mem["modell"]
        print(
            f"  {name:<16} {len(neu)} neue Aufheizphasen, Modell: {m['a']:+.2f} {m['b']:+.3f}·außen °C/h "
            f"(aus {m['n']}), Vorheiz-Marge {alt:.2f} → {mem['marge']:.2f}"
        )

    sp.zustand["rueckkehr"] = lernen.rueckkehrzeiten(protokoll, e.zeitzone)
    if sp.zustand["rueckkehr"]:
        tage = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]
        print("  Typische Heimkehr: " + ", ".join(f"{tage[int(k)]} {v}" for k, v in sorted(sp.zustand["rueckkehr"].items())))
    sp.zustand["letztes_lernen"] = datetime.now(e.zeitzone).date().isoformat()
    sp.protokoll_kuerzen()
    sp.sichern()


def status(client: api.TadoClient, sp: Speicher, e: logik.Einstellungen) -> None:
    home = _haus(client, sp)
    gemessen, aussen = _aussentemperatur(client, sp, home, e)
    print(f"Zuhause-ID {home}, draußen {gemessen}°C (wirksam {aussen}°C)")
    for z in sp.zustand["zonen_liste"]:
        mem = sp.zone(z["id"])
        r = lernen.rate_fuer(mem.get("modell"), aussen)
        r_ = e.raum(z["name"])
        print(f"  {z['name']:<16} heizt ca. {r:.2f} °C/h bei diesem Wetter, Marge {mem.get('marge', 1.0):.2f}, "
              f"{len(mem['proben'])} Messungen; Ziele {r_.komfort}/{r_.nacht}/{r_.abwesend}°C (Komfort/Nacht/weg)")
    print("Typische Heimkehr:", sp.zustand.get("rueckkehr") or "noch nicht gelernt")
    print("Zuletzt gelernt:", sp.zustand.get("letztes_lernen", "nie"))
    if client.verbleibend is not None:
        print(f"tado-Kontingent heute noch: {client.verbleibend} Aufrufe")
    sp.sichern()


def schleife(client: api.TadoClient, sp: Speicher, e: logik.Einstellungen, trocken: bool) -> None:
    while True:
        vorher = client.aufrufe
        try:
            jetzt = datetime.now(e.zeitzone)
            if sp.zustand.get("letztes_lernen") != jetzt.date().isoformat() and jetzt.hour >= 3:
                lernen_befehl(client, sp, e)
            lauf(client, sp, e, trocken)
            pause = _pause(client, e, max(client.aufrufe - vorher, 2), len(sp.zustand.get("zonen_liste", [])))
        except api.LimitErreicht as ex:
            log.warning("%s", ex)
            pause = client.reset_in_s or 3600
        except Exception:
            log.exception("Fehler im Durchlauf – versuche es später erneut")
            pause = e.intervall_min * 60
        sp.zustand["naechster_abstand_min"] = max(e.intervall_min, int(pause // 60))
        sp.sichern()
        print(f"   nächster Durchlauf in {int(pause // 60)} min"
              + (f", tado-Kontingent: {client.verbleibend}" if client.verbleibend is not None else ""))
        time.sleep(pause)


def _pause(client: api.TadoClient, e: logik.Einstellungen, pro_lauf: int, zonen: int) -> float:
    """Teilt das restliche Tageskontingent gleichmäßig bis zum Reset auf."""
    basis = e.intervall_min * 60
    if client.verbleibend is None or not client.reset_in_s:
        return basis
    reserve = zonen + 5  # für das nächtliche Lernen
    moeglich = (client.verbleibend - reserve) // pro_lauf
    if moeglich <= 0:
        return max(basis, client.reset_in_s + 60)
    return max(basis, client.reset_in_s / moeglich)


def main(argv=None) -> None:
    p = argparse.ArgumentParser(prog="tado_heizung", description="Hält die Wohnung warm – angepasst an Anwesenheit und Wetter.")
    p.add_argument("befehl", choices=["login", "lauf", "lernen", "schleife", "status"])
    p.add_argument("--trocken", action="store_true", help="nur anzeigen, nichts an tado senden")
    p.add_argument("--konfig", type=Path, default=ORDNER / "konfig.toml")
    p.add_argument("--datum", help="für 'lernen': Tag im Format JJJJ-MM-TT (Standard: gestern)")
    p.add_argument("-v", action="store_true", help="ausführliche Ausgabe")
    a = p.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if a.v else logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    client = api.TadoClient(ORDNER / "token.json")
    if a.befehl == "login":
        client.login()
        return
    if not a.konfig.exists():
        raise SystemExit(f"Keine Konfiguration gefunden: {a.konfig}\nKopiere konfig.beispiel.toml dorthin und passe sie an.")
    e = logik.lade_einstellungen(a.konfig)
    sp = Speicher(ORDNER)
    if a.befehl == "lauf":
        lauf(client, sp, e, a.trocken)
    elif a.befehl == "lernen":
        lernen_befehl(client, sp, e, date.fromisoformat(a.datum) if a.datum else None)
    elif a.befehl == "status":
        status(client, sp, e)
    else:
        schleife(client, sp, e, a.trocken)


if __name__ == "__main__":
    main()
