"""Schlanker Client für die (inoffizielle) tado° REST-API v2.

Anmeldung läuft über den OAuth2-Device-Code-Flow, den tado seit 2025 verlangt:
Einmal `python -m tado_heizung login` ausführen, Link im Browser bestätigen,
danach wird nur noch das (rotierende) Refresh-Token in einer Datei gespeichert.

tado begrenzt die Anzahl der API-Aufrufe pro Tag (ohne Auto-Assist-Abo sehr
knapp). Der Client liest die verbleibenden Aufrufe aus dem `RateLimit`-Header
mit, damit das Programm seinen Takt daran anpassen kann.
"""

from __future__ import annotations

import json
import logging
import os
import re
import time
from pathlib import Path
from typing import Any

import requests

log = logging.getLogger(__name__)

CLIENT_ID = "1bb50063-6b0c-4d11-bd99-387f4a91cc46"  # öffentliche Client-ID der tado-Web-App
AUTH_URL = "https://login.tado.com/oauth2/device_authorize"
TOKEN_URL = "https://login.tado.com/oauth2/token"
API_URL = "https://my.tado.com/api/v2"
OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"


class TadoFehler(Exception):
    pass


class LimitErreicht(TadoFehler):
    """tado hat mit HTTP 429 geantwortet: Tageskontingent aufgebraucht."""


class TadoClient:
    def __init__(self, token_datei: Path, session: requests.Session | None = None):
        self.token_datei = Path(token_datei)
        self.s = session or requests.Session()
        self._access: str | None = None
        self._ablauf = 0.0
        self.verbleibend: int | None = None  # laut tado verbleibende Aufrufe heute
        self.reset_in_s: int | None = None  # Sekunden bis das Kontingent zurückgesetzt wird
        self.aufrufe = 0  # Zähler für diesen Prozess

    # ------------------------------------------------------------------ Login
    def login(self, ausgabe=print) -> None:
        r = self.s.post(AUTH_URL, data={"client_id": CLIENT_ID, "scope": "offline_access"}, timeout=20)
        r.raise_for_status()
        d = r.json()
        ausgabe("Bitte diesen Link öffnen und mit deinem tado-Konto bestätigen:")
        ausgabe(f"  {d['verification_uri_complete']}")
        ausgabe(f"(Code zur Kontrolle: {d['user_code']})")
        intervall = int(d.get("interval", 5))
        frist = time.time() + int(d.get("expires_in", 300))
        while time.time() < frist:
            time.sleep(intervall)
            t = self.s.post(
                TOKEN_URL,
                data={
                    "client_id": CLIENT_ID,
                    "device_code": d["device_code"],
                    "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
                },
                timeout=20,
            )
            if t.status_code == 200:
                self._tokens_merken(t.json())
                ausgabe("Angemeldet. Token gespeichert in " + str(self.token_datei))
                return
            fehler = _json_oder_leer(t).get("error")
            if fehler == "authorization_pending":
                continue
            if fehler == "slow_down":
                intervall += 5
                continue
            raise TadoFehler(f"Anmeldung fehlgeschlagen: {t.status_code} {t.text[:200]}")
        raise TadoFehler("Anmeldung abgelaufen – bitte erneut versuchen.")

    def _tokens_merken(self, d: dict) -> None:
        self._access = d["access_token"]
        self._ablauf = time.time() + int(d.get("expires_in", 600)) - 30
        self.token_datei.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.token_datei.with_suffix(".tmp")
        tmp.write_text(json.dumps({"refresh_token": d["refresh_token"]}))
        os.chmod(tmp, 0o600)
        tmp.replace(self.token_datei)  # atomar, das Refresh-Token rotiert bei jedem Abruf

    def _token(self) -> str:
        if self._access and time.time() < self._ablauf:
            return self._access
        if not self.token_datei.exists():
            raise TadoFehler("Nicht angemeldet. Bitte zuerst `python -m tado_heizung login` ausführen.")
        refresh = json.loads(self.token_datei.read_text())["refresh_token"]
        r = self.s.post(
            TOKEN_URL,
            data={"client_id": CLIENT_ID, "grant_type": "refresh_token", "refresh_token": refresh},
            timeout=20,
        )
        if r.status_code != 200:
            raise TadoFehler(
                "Token konnte nicht erneuert werden (länger als 30 Tage nicht benutzt?). "
                "Bitte `python -m tado_heizung login` erneut ausführen."
            )
        self._tokens_merken(r.json())
        return self._access  # type: ignore[return-value]

    # ---------------------------------------------------------------- Anfragen
    def _anfrage(self, methode: str, pfad: str, **kw) -> Any:
        for versuch in range(2):
            r = self.s.request(
                methode,
                f"{API_URL}/{pfad}",
                headers={"Authorization": f"Bearer {self._token()}"},
                timeout=20,
                **kw,
            )
            self.aufrufe += 1
            self._limit_lesen(r.headers)
            if r.status_code == 401 and versuch == 0:
                self._access = None
                continue
            if r.status_code == 429:
                raise LimitErreicht("tado-Tageslimit erreicht – warte bis zum Reset.")
            if r.status_code >= 400:
                raise TadoFehler(f"{methode} {pfad}: HTTP {r.status_code} {r.text[:200]}")
            return r.json() if r.content else None
        raise TadoFehler("Nicht autorisiert.")

    def _limit_lesen(self, headers) -> None:
        wert = headers.get("RateLimit") or headers.get("ratelimit")
        if not wert:
            return
        m = re.search(r"\br=(\d+)", wert)
        if m:
            self.verbleibend = int(m.group(1))
        m = re.search(r"\bt=(\d+)", wert)
        if m:
            self.reset_in_s = int(m.group(1))

    # Endpunkte ---------------------------------------------------------------
    def ich(self) -> dict:
        return self._anfrage("GET", "me")

    def zuhause(self, home: int) -> dict:
        return self._anfrage("GET", f"homes/{home}")

    def anwesenheit(self, home: int) -> str:
        """'HOME' oder 'AWAY' – das Ergebnis der tado-Geofencing-Erkennung."""
        return self._anfrage("GET", f"homes/{home}/state").get("presence", "HOME")

    def wetter(self, home: int) -> dict:
        return self._anfrage("GET", f"homes/{home}/weather")

    def zonen(self, home: int) -> list[dict]:
        return self._anfrage("GET", f"homes/{home}/zones")

    def zonen_zustand(self, home: int) -> dict[str, dict]:
        """Zustand aller Räume in EINEM Aufruf (spart Kontingent)."""
        return self._anfrage("GET", f"homes/{home}/zoneStates").get("zoneStates", {})

    def overlay_setzen(self, home: int, zone: int, celsius: float, dauer_s: int) -> None:
        body = {
            "setting": {"type": "HEATING", "power": "ON", "temperature": {"celsius": round(celsius, 1)}},
            "termination": {"typeSkillBasedApp": "TIMER", "durationInSeconds": int(dauer_s)},
        }
        self._anfrage("PUT", f"homes/{home}/zones/{zone}/overlay", json=body)

    def overlay_loeschen(self, home: int, zone: int) -> None:
        self._anfrage("DELETE", f"homes/{home}/zones/{zone}/overlay")

    def tagesbericht(self, home: int, zone: int, datum: str) -> dict:
        """Verlauf eines Raumes für einen Tag (Innentemperatur, Sollwerte, Wetter)."""
        return self._anfrage("GET", f"homes/{home}/zones/{zone}/dayReport", params={"date": datum})


def vorhersage(lat: float, lon: float, stunden: int = 6) -> tuple[float, list[float]]:
    """Aktuelle Außentemperatur und stündliche Vorhersage von Open-Meteo.

    Kostenlos, ohne Schlüssel und zählt nicht gegen das tado-Kontingent.
    Koordinaten werden auf ~1 km gerundet.
    """
    r = requests.get(
        OPEN_METEO_URL,
        params={
            "latitude": round(lat, 2),
            "longitude": round(lon, 2),
            "current": "temperature_2m",
            "hourly": "temperature_2m",
            "forecast_hours": stunden,
            "timezone": "auto",
        },
        timeout=20,
    )
    r.raise_for_status()
    d = r.json()
    return d["current"]["temperature_2m"], [t for t in d["hourly"]["temperature_2m"] if t is not None]


def _json_oder_leer(r: requests.Response) -> dict:
    try:
        return r.json()
    except ValueError:
        return {}
