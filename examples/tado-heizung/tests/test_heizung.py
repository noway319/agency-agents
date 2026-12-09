from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from tado_heizung import lernen, logik

TZ = ZoneInfo("Europe/Berlin")
KONFIG = Path(__file__).parent.parent / "konfig.beispiel.toml"


def e():
    return logik.lade_einstellungen(KONFIG)


def dt(tag, hh, mm=0):  # tag: 7.12.2026 ist ein Montag
    return datetime(2026, 12, tag, hh, mm, tzinfo=TZ)


def test_konfig_und_raeume():
    k = e()
    assert k.raum("Schlafzimmer").komfort == 19.0
    assert k.raum("Schlafzimmer").abwesend == 17.0  # vom Standard geerbt
    assert k.raum("Küche").komfort == 21.0
    assert k.perioden[0][0] == (time(6), time(8, 30))
    assert k.perioden[5] == [(time(7, 30), time(23))]


def test_kompensation_interpoliert():
    k = e().kompensation
    assert logik.interpoliere(k, -20) == 1.0
    assert abs(logik.interpoliere(k, -5) - 0.75) < 1e-9
    assert logik.interpoliere(k, 20) == -0.5  # mild draußen → etwas kühler


def test_komfortzeit_mit_wetterzuschlag():
    r = logik.entscheide(dt(7, 18), "HOME", 21.0, 0.0, logik.Raum(), e())
    assert r.ziel == 21.5 and "Komfort" in r.grund


def test_nachtabsenkung():
    r = logik.entscheide(dt(7, 23), "HOME", 20.0, 10.0, logik.Raum(), e())
    assert r.ziel == 18.0


def test_vorheizen_vor_komfortbeginn():
    # 17 °C innen, Ziel 21.5 → 4.5 K bei 1.5 K/h = 3 h, aber max 3 h → ab 03:00 heizen
    r = logik.entscheide(dt(8, 3, 30), "HOME", 17.0, 0.0, logik.Raum(), e(), rate=1.5)
    assert r.ziel == 21.5 and "Vorheizen" in r.grund
    r = logik.entscheide(dt(8, 2, 0), "HOME", 17.0, 0.0, logik.Raum(), e(), rate=1.5)
    assert r.ziel == 18.0


def test_schneller_raum_heizt_spaeter_vor():
    r = logik.entscheide(dt(8, 5, 0), "HOME", 20.0, 10.0, logik.Raum(), e(), rate=3.0)
    assert r.ziel == 18.0  # 1 K / 3 K/h = 20 min → um 5:00 noch zu früh
    r = logik.entscheide(dt(8, 5, 45), "HOME", 20.0, 10.0, logik.Raum(), e(), rate=3.0)
    assert r.ziel == 21.0


def test_abwesend_und_rueckkehr():
    k = e()
    r = logik.entscheide(dt(7, 12), "AWAY", 20.0, 0.0, logik.Raum(), k)
    assert r.ziel == 17.0
    r = logik.entscheide(dt(7, 16, 30), "AWAY", 18.0, 0.0, logik.Raum(), k, rate=1.0, rueckkehr=dt(7, 17, 30))
    assert r.ziel == 21.5 and "Vorheizen" in r.grund


def test_frostschutz():
    k = e()
    r = logik.entscheide(dt(7, 12), "AWAY", 10.0, -15.0, logik.Raum(abwesend=8.0), k)
    assert r.ziel == 12.0


def _bericht():
    t0 = datetime(2026, 12, 8, 4, 0, tzinfo=TZ)
    punkte = []
    for i in range(16):  # alle 15 min, +0.5 °C je Viertelstunde bis 21
        temp = min(17.0 + 0.5 * i, 21.0)
        punkte.append({"timestamp": (t0 + timedelta(minutes=15 * i)).isoformat(), "value": {"celsius": temp}})
    return {
        "measuredData": {"insideTemperature": {"dataPoints": punkte}},
        "settings": {"dataIntervals": [
            {"from": t0.isoformat(), "to": (t0 + timedelta(hours=4)).isoformat(),
             "value": {"type": "HEATING", "power": "ON", "temperature": {"celsius": 21.0}}},
        ]},
        "weather": {"condition": {"dataIntervals": [
            {"from": t0.isoformat(), "to": (t0 + timedelta(hours=6)).isoformat(),
             "value": {"state": "CLOUDY", "temperature": {"celsius": -2.0}}},
        ]}},
    }


def test_aufheizrate_aus_tagesbericht():
    p = lernen.aufheizproben(_bericht())
    assert len(p) == 1
    # 17 → 21 (erster Wert ≥ Soll-0.2) in 2 h = 2.0 °C/h
    assert p[0]["rate"] == 2.0
    assert p[0]["aussen"] == -2.0


def test_modell_lernt_kaelteabhaengigkeit():
    proben = [{"zeit": str(i), "aussen": a, "rate": 1.5 + 0.05 * a} for i, a in enumerate([-8, -3, 0, 4, 8, 12])]
    m = lernen.modell_anpassen(proben)
    assert abs(m["a"] - 1.5) < 1e-6 and abs(m["b"] - 0.05) < 1e-6
    assert lernen.rate_fuer(m, -10) < lernen.rate_fuer(m, 10)
    assert lernen.rate_fuer(None, 0) == lernen.STANDARD_RATE


def test_marge_steigt_wenn_zu_spaet_warm():
    beginn = dt(8, 6)
    zu_kalt = [{"zeit": dt(8, 6, 10).isoformat(), "anwesenheit": "HOME", "innen": 19.5, "ziel": 21.0}]
    assert lernen.marge_anpassen(1.0, zu_kalt, [beginn], 30) == 1.15
    warm = [{"zeit": dt(8, 6, 10).isoformat(), "anwesenheit": "HOME", "innen": 21.0, "ziel": 21.0}]
    assert lernen.marge_anpassen(1.0, warm, [beginn], 30) == 0.97


def test_rueckkehrzeit_gelernt():
    prot = []
    for woche in range(3):
        tag = date(2026, 11, 16) + timedelta(weeks=woche)  # Montage
        for hh, mm, wo in [(12, 0, "AWAY"), (17, 0 + woche * 10, "HOME"), (18, 0, "HOME")]:
            prot.append({"zeit": datetime.combine(tag, time(hh, mm), tzinfo=TZ).isoformat(), "anwesenheit": wo})
    muster = lernen.rueckkehrzeiten(prot, TZ, heute=date(2026, 12, 9))
    assert muster == {"0": "17:10"}
    assert lernen.erwartete_rueckkehr(dt(14, 9), muster) == dt(14, 17, 10)


def test_raum_mit_eigenem_zeitplan():
    k = e()
    bad = k.raum("Bad")
    assert bad.perioden[0][0] == (time(5, 30), time(8))
    assert logik.entscheide(dt(7, 12), "HOME", 22.0, 12.0, bad, k).ziel == 18.0   # Bad mittags abgesenkt
    assert logik.entscheide(dt(7, 17), "HOME", 21.0, 10.0, k.raum("Küche"), k).ziel == 21.0


def test_mild_draussen_etwas_kuehler():
    r = logik.entscheide(dt(7, 18), "HOME", 21.0, 15.0, logik.Raum(), e())
    assert r.ziel == 20.5 and "-0.5" in r.grund
