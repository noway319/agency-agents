# tado-heizung – hält die Wohnung warm, passend zu euch und zum Wetter

Ein kleines Python-Programm, das eure tado°-Heizung selbst steuert. Es entscheidet für jeden Raum, wie warm es gerade sein soll, und lernt jeden Tag aus den Daten vom Vortag dazu.

## Was es macht

Alle 30 Minuten (einstellbar):

1. **Anwesenheit**: Es fragt bei tado nach, ob jemand zuhause ist (Geofencing über eure Handys).
2. **Wetter**: Es holt die Außentemperatur und die Vorhersage für die nächsten Stunden. Die Daten kommen von Open-Meteo, das ist kostenlos und braucht keinen Schlüssel. Fällt Open-Meteo aus, nimmt es das tado-Wetter.
3. **Entscheidung pro Raum**:
   - **Jemand da + Komfortzeit** → Komforttemperatur, bei Kälte draußen etwas mehr (z. B. +0,5 °C bei 0 °C), weil kalte Wände die Luft kühler wirken lassen.
   - **Jemand da + Nacht** → Absenkung. Vor der nächsten Komfortzeit wird **rechtzeitig vorgeheizt**. Wie lange vorher, rechnet das Programm aus: Wie kalt ist der Raum gerade, wie schnell heizt er bei diesem Wetter auf, wie pünktlich hat das früher geklappt.
   - **Niemand da** → Abwesenheitstemperatur. Hat es gelernt, dass ihr z. B. montags meist gegen 17:10 heimkommt, heizt es vorher wieder hoch.
   - **Fenster offen** → nichts tun, das regelt tado selbst.
   - **Jemand hat in der App von Hand verstellt** → das bleibt so, bis die manuelle Einstellung endet.
   - Nie unter die Frostschutztemperatur (Standard 12 °C).
4. Es schickt nur dann etwas an tado, wenn sich der Sollwert ändert.

**Jeden Tag ab 3 Uhr lernt es aus dem Vortag:**

- **Aufheizgeschwindigkeit je Raum**: Aus dem tado-Tagesbericht misst es, wie schnell jeder Raum warm wurde und bei welcher Außentemperatur. Daraus entsteht ein Modell, z. B. „Wohnzimmer: 1,8 °C/h bei 5 °C, 1,2 °C/h bei −5 °C“.
- **Pünktlichkeit**: War ein Raum zu Beginn der Komfortzeit noch zu kalt, fängt das Programm künftig früher an zu heizen. War er pünktlich warm, fängt es etwas später an und spart Energie.
- **Heimkehrzeiten** je Wochentag, aus den letzten 4 Wochen.

### Sicherheit

Das Programm setzt in tado nur **zeitlich begrenzte** Einstellungen (ca. 2–4 Stunden). Stürzt es ab oder ist der Rechner aus, übernimmt danach automatisch wieder euer normaler tado-Zeitplan. Die Heizung bleibt also nie auf einem falschen Wert hängen.

## Schnellstart auf einem Raspberry Pi

Auf einer FRITZ!Box oder einem anderen Provider-Router kann das Programm nicht laufen. Am einfachsten ist ein **Raspberry Pi Zero 2 W**, der per WLAN neben dem Router liegt und etwa 1 Watt braucht.

1. Mit dem [Raspberry Pi Imager](https://www.raspberrypi.com/software/) „Raspberry Pi OS Lite (64-bit)“ auf die Speicherkarte schreiben. Im Imager über das Zahnrad WLAN, Benutzername/Passwort und **SSH** einstellen.
2. Den Pi einstecken, ein paar Minuten warten, dann vom PC aus verbinden: `ssh <benutzer>@<name>.local` (Windows: in der Eingabeaufforderung).
3. Auf dem Pi:

   ```bash
   sudo apt-get install -y git
   git clone --depth 1 -b claude/sweet-galileo-voab2g https://github.com/noway319/agency-agents.git
   cd agency-agents/examples/tado-heizung
   nano ~/konfig.toml          # eure Konfiguration hineinkopieren, speichern mit Strg+O, Enter, Strg+X
   ./installieren.sh ~/konfig.toml
   ```

   Das Skript richtet alles ein. Es fragt einmal nach der tado-Anmeldung (Link öffnen, bestätigen), macht einen Probelauf und startet dann den Dienst.

## Einrichtung

Ihr braucht Python 3.11 oder neuer auf einem Rechner, der durchläuft (Raspberry Pi, NAS, Heimserver).

```bash
cd examples/tado-heizung
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt

mkdir -p ~/.tado-heizung
cp konfig.beispiel.toml ~/.tado-heizung/konfig.toml
nano ~/.tado-heizung/konfig.toml      # Zeiten, Temperaturen und Raumnamen anpassen

python -m tado_heizung login          # Link öffnen, bei tado bestätigen (nur einmal)
python -m tado_heizung lauf --trocken # nur anzeigen, was es tun würde
```

Die Raumnamen in der Konfiguration müssen genau so heißen wie in der tado-App. Räume ohne eigenen Abschnitt bekommen die Werte aus `[raeume.standard]`.

Beispielausgabe:

```
09.12. 16:15  zuhause, draußen -1.0°C
  Wohnzimmer       19.4°C → 21.6°C  Komfortzeit (+0.6 wegen -2°C draußen)  [setze 21.6°C]
  Schlafzimmer     20.1°C  manuell auf 22°C gestellt – respektiere ich
  Bad              18.0°C  Fenster offen, lasse tado machen
```

## Dauerhaft laufen lassen

**Variante A – als Dienst (empfohlen):** regelt und lernt automatisch nachts.

`/etc/systemd/system/tado-heizung.service`:

```ini
[Unit]
Description=tado-heizung
After=network-online.target

[Service]
User=pi
WorkingDirectory=/home/pi/agency-agents/examples/tado-heizung
ExecStart=/home/pi/agency-agents/examples/tado-heizung/.venv/bin/python -m tado_heizung schleife
Restart=always
RestartSec=300

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable --now tado-heizung
journalctl -u tado-heizung -f   # zuschauen
```

**Variante B – per cron:**

```cron
*/30 * * * *  cd ~/agency-agents/examples/tado-heizung && .venv/bin/python -m tado_heizung lauf   >> ~/.tado-heizung/log.txt 2>&1
15 3 * * *    cd ~/agency-agents/examples/tado-heizung && .venv/bin/python -m tado_heizung lernen >> ~/.tado-heizung/log.txt 2>&1
```

## Befehle

| Befehl | Wirkung |
|---|---|
| `login` | einmalig bei tado anmelden |
| `lauf [--trocken]` | einmal messen und einstellen |
| `lernen [--datum JJJJ-MM-TT]` | aus einem Tag lernen (Standard: gestern) |
| `schleife [--trocken]` | dauerhaft: regeln + jede Nacht lernen |
| `status` | zeigt Gelerntes: Aufheizraten, Margen, Heimkehrzeiten |

Daten liegen in `~/.tado-heizung/`: `zustand.json` (Gelerntes), `protokoll.jsonl` (die letzten 35 Tage), `token.json` (Anmeldung, nur für euch lesbar). Mit der Umgebungsvariable `TADO_HEIZUNG_DIR` lässt sich der Ordner ändern.

## Wichtig: tado-Anfragelimit

tado begrenzt die API-Aufrufe pro Tag. **Ohne Auto-Assist-Abo sind es nur etwa 100 Aufrufe am Tag.** Das Programm spart deshalb:

- pro Durchlauf normalerweise nur **2 Aufrufe** (Anwesenheit und alle Räume zusammen), dazu 1 je geändertem Raum
- Wetter kommt von Open-Meteo und zählt nicht gegen das Limit
- in der `schleife` liest es das verbleibende Kontingent aus der tado-Antwort, verteilt den Rest gleichmäßig bis zum Reset und hält Aufrufe für das nächtliche Lernen zurück

Ohne Abo werden aus 30 Minuten so je nach Anzahl der Räume eher 40–60 Minuten. Mit Abo bleibt es bei eurem Intervall. Bei **cron** gibt es diese Anpassung nicht. Ohne Abo dort besser `*/45` oder `0 *` (stündlich) eintragen.

## Hinweise

- Die tado-API ist nicht offiziell dokumentiert. Ändert tado etwas, muss das Programm eventuell angepasst werden.
- Das Programm ersetzt nicht den tado-Zeitplan, es arbeitet darüber. Den normalen Zeitplan am besten ähnlich einstellen, dann ist auch der Rückfall sinnvoll.
- Tests: `pip install pytest && python -m pytest`
