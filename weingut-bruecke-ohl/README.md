# Neue Website für das Weingut Brücke-Ohl (Entwurf)

Ansehen: `index.html` öffnen, oder `python3 -m http.server` in diesem Ordner starten und http://localhost:8000 aufrufen.
Statische Seite ohne Baukasten und ohne Server-Code; sie läuft bei jedem Webhoster.

## Drei Entwürfe
| Version | Datei | Idee |
|---|---|---|
| 1 | `index.html` | Ruhig und hochwertig, Bogen mit Film |
| 2 | `version-2/index.html` | „Plakat“: Farbe, große Schrift, Wein-Finder, 6er-Kiste |
| 3 | `version-3/index.html` | „Der Keller“: 3D-Gang durchs Gewölbe, drehbare Flasche |

Version 2 und 3 nutzen dieselben Daten, Warenkorb und Formulare wie Version 1.
Ihre HTML-Dateien entstehen aus `tools/vorlage-*.html` mit `python3 tools/build_versions.py`; `keller.js` aus `tools/keller.src.js` mit esbuild und three.

| Was | Wo |
|---|---|
| Weine, Preise, Termine, Sonderöffnungszeiten | `assets/js/daten.js` |
| Reguläre Öffnungszeiten | `index.html` (Tabelle, Schema-Daten) und `assets/js/app.js` (`REGULAER`) |
| Vermarktung, Quicklinks, Aufsteller | `marketing/` |
| Bilder, Film, QR-Codes neu erzeugen | `tools/` |

## Vor dem Start klären
**Rechtlich (prüfen lassen)**
- Impressum und Datenschutz: markierte Lücken füllen.
- „inkl. MwSt.“ an den Preisen bestätigen und ergänzen.
- Alkoholgehalt je Wein, Zutaten und Nährwerte (bei Wein ab Jahrgang 2024 im Online-Verkauf), Allergenangabe.
- AGB, Widerrufsbelehrung, Verpackungsregister (LUCID), Altersprüfung bei der Zustellung.

**Shop**
- Er sammelt Bestellungen und öffnet eine E-Mail. Bezahlen geht noch nicht. Für echten Checkout braucht es einen Anbieter (z. B. Shopify, WooCommerce).
- Annahme: Abholung ist möglich und kostenlos.
- Annahme Versand: Zwischenmengen zahlen die nächste Stufe (2 Flaschen wie 3), über 12 Flaschen mehrere Pakete.
- Echte Flaschenfotos ersetzen die gezeichneten Flaschen.

**Inhalte**
- Nicht übernommen, weil Datum und Wochentag nicht passen oder der Tag fehlt: Ostermarkt („13. & 14.04.“), Bauernmarkt und 83. Große Weinprobe („10./11.09.“), Quizabend Oktober („xx.10.“).
- Kartenverkauf Quiz: „Bücherkiste“ oder „Bücherliste“? Verwendet ist „Bücherkiste“.
- Sonn- und Feiertage Mai/Juni sowie Ostern: Ende 21 Uhr angenommen.
- Preise für Weinprobe, Planwagen und Keller fehlen auf der alten Seite.
- Zuordnung der Rebsorten zu den Lagen stammt aus der Weinliste.
- Fotorechte und Einverständnis der abgebildeten Personen bestätigen.

**Film**
`weinzeit-web.mp4` und `weinzeit-reel.mp4` sind Bilderfilme aus den Fotos der alten Website. Ein echter Dreh in der Wein-Zeit mit Gästen (30 Sekunden vom Handy reichen) wäre der nächste Schritt.
