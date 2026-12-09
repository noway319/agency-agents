"""Zustand (gelernte Werte) und Protokoll auf der Festplatte."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path


class Speicher:
    def __init__(self, ordner: Path):
        self.ordner = Path(ordner)
        self.ordner.mkdir(parents=True, exist_ok=True)
        self.zustand_datei = self.ordner / "zustand.json"
        self.protokoll_datei = self.ordner / "protokoll.jsonl"
        self.zustand: dict = json.loads(self.zustand_datei.read_text()) if self.zustand_datei.exists() else {}

    def sichern(self) -> None:
        tmp = self.zustand_datei.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.zustand, indent=2, ensure_ascii=False))
        tmp.replace(self.zustand_datei)

    def zone(self, zid) -> dict:
        return self.zustand.setdefault("zonen", {}).setdefault(str(zid), {"proben": [], "marge": 1.0})

    def protokollieren(self, eintrag: dict) -> None:
        with self.protokoll_datei.open("a", encoding="utf-8") as f:
            f.write(json.dumps(eintrag, ensure_ascii=False) + "\n")

    def protokoll(self) -> list[dict]:
        if not self.protokoll_datei.exists():
            return []
        zeilen = []
        for z in self.protokoll_datei.read_text(encoding="utf-8").splitlines():
            try:
                zeilen.append(json.loads(z))
            except ValueError:
                continue
        return zeilen

    def protokoll_kuerzen(self, tage: int = 35) -> None:
        grenze = datetime.now(timezone.utc) - timedelta(days=tage)
        behalten = [e for e in self.protokoll() if datetime.fromisoformat(e["zeit"]) >= grenze]
        tmp = self.protokoll_datei.with_suffix(".tmp")
        tmp.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in behalten), encoding="utf-8")
        tmp.replace(self.protokoll_datei)
