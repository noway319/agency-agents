"use strict";
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const euro = v => v.toLocaleString("de-DE", { style: "currency", currency: "EUR" });
const MAIL = "info@weingut-bruecke-ohl.de";

/* Zeit in Groß-Umstadt, unabhängig von der Uhr des Besuchers */
function berlin() {
  const t = Object.fromEntries(new Intl.DateTimeFormat("en-CA", { timeZone: "Europe/Berlin", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23" })
    .formatToParts(new Date()).map(p => [p.type, p.value]));
  return { datum: `${t.year}-${t.month}-${t.day}`, stunde: +t.hour + t.minute / 60 };
}
const plusTage = (d, n) => new Date(Date.parse(d + "T12:00:00Z") + n * 864e5).toISOString().slice(0, 10);
const wochentag = d => new Date(d + "T12:00:00Z").getUTCDay();
const REGULAER = [[[16, 21]], [], [[16, 21]], [[16, 21]], [[16, 21]], [[16, 22]], [[11, 22]]];
const zeiten = d => SONDERZEITEN[d] ?? REGULAER[wochentag(d)];
const uhr = h => `${h % 24} Uhr`;

function status() {
  const { datum, stunde } = berlin();
  const gestern = zeiten(plusTage(datum, -1)).find(([, bis]) => stunde + 24 < bis);
  const jetzt = gestern || zeiten(datum).find(([von, bis]) => stunde >= von && stunde < bis);
  const el = $("[data-status]");
  el.classList.toggle("offen", !!jetzt);
  if (jetzt) el.textContent = `Jetzt geöffnet, bis ${uhr(jetzt[1])}`;
  else {
    for (let i = 0; i < 14; i++) {
      const d = plusTage(datum, i);
      const next = zeiten(d).find(([von]) => i > 0 || von > stunde);
      if (next) {
        const tag = i === 0 ? "heute" : i === 1 ? "morgen" : "am " + new Date(d + "T12:00:00Z").toLocaleDateString("de-DE", { weekday: "long", day: "numeric", month: "long" });
        el.textContent = `Wieder offen ${tag} ab ${uhr(next[0])}`;
        break;
      }
    }
  }
  $$(".zeiten tr").forEach(tr => tr.classList.toggle("heute", !SONDERZEITEN[datum] && tr.dataset.tage.split(" ").includes(String(wochentag(datum)))));
}

/* Termine */
let alleTermine = false;
function termine() {
  const kommend = TERMINE.filter(t => t[0] >= berlin().datum);
  $(".terminliste").innerHTML = (alleTermine ? kommend : kommend.slice(0, 6))
    .map(([, datum, titel, info]) => `<li><time>${datum}</time><h3>${titel}</h3><p>${info}</p></li>`).join("")
    || "<li><p>Neue Termine folgen. Ruf uns an: 06078 2286.</p></li>";
  const knopf = $("[data-alle-termine]");
  knopf.hidden = kommend.length <= 6;
  knopf.textContent = alleTermine ? "Weniger Termine zeigen" : `Alle ${kommend.length} Termine zeigen`;
}
$("[data-alle-termine]").addEventListener("click", () => { alleTermine = !alleTermine; termine(); });

/* Shop */
const FARBEN = { weiss: ["#5d7340", "#d8c77a"], rose: ["#d98a86", "#f3c4bb"], rot: ["#3a1114", "#8a1c17"], sekt: ["#1d3226", "#e2b657"], brand: ["#cfd9d6", "#8a5a2b"] };
function flasche([nr, art, , jahr]) {
  const [glas, kapsel] = FARBEN[art];
  const form = art === "sekt" ? "M23 4h14v40c0 14 13 20 13 38v92q0 6-6 6H16q-6 0-6-6V82c0-18 13-24 13-38z"
    : art === "brand" ? "M24 30h12v22q16 6 16 22v100q0 6-6 6H14q-6 0-6-6V74q0-16 16-22z"
    : "M24 4h12v52c0 12 11 18 11 34v84q0 6-6 6H19q-6 0-6-6V90c0-16 11-22 11-34z";
  const oben = art === "brand" ? 30 : 4;
  return `<svg viewBox="0 0 60 184" aria-hidden="true"><path d="${form}" fill="${glas}"/><rect x="22.5" y="${oben}" width="15" height="24" rx="2" fill="${kapsel}"/>
  <rect x="14" y="108" width="32" height="50" fill="#f6f6f1"/><text x="30" y="124" text-anchor="middle" font-size="7" fill="#1f0f0c">BRÜCKE</text><text x="30" y="133" text-anchor="middle" font-size="7" fill="#1f0f0c">OHL</text><text x="30" y="150" text-anchor="middle" font-size="8" fill="#8a1c17">${jahr ?? "Nr. " + nr}</text></svg>`;
}
const filter = { art: "", geschmack: "" };
function shop() {
  const liste = WEINE.filter(w => (!filter.art || w[1] === filter.art) && (!filter.geschmack || w[4] === filter.geschmack));
  $(".treffer").textContent = liste.length ? `${liste.length} ${liste.length === 1 ? "Flasche" : "Flaschen"} zur Auswahl` : "Dazu haben wir gerade nichts. Wähle einen anderen Geschmack.";
  $(".weine").innerHTML = liste.map(w => {
    const [nr, , name, jahr, geschmack, lage, liter, preis, weg] = w;
    return `<li class="${weg ? "weg" : ""}">${flasche(w)}<div>
      <h3>${name}</h3>
      <p>${[jahr, geschmack].filter(Boolean).join(" ")}${lage ? `<br>${lage}` : ""}</p>
      <p class="preis">${euro(preis)} <small>${liter.toLocaleString("de-DE")} l, ${euro(preis / liter)}/l</small></p>
      ${weg ? '<p class="leer">Ausgetrunken. Neuer Jahrgang ab März 2027.</p>' : `<button type="button" data-rein="${nr}" aria-label="${name} ${geschmack} in den Warenkorb">In den Warenkorb</button>`}
    </div></li>`;
  }).join("");
}
$$("[data-filter]").forEach(gruppe => gruppe.addEventListener("click", e => {
  const b = e.target.closest("button"); if (!b) return;
  filter[gruppe.dataset.filter] = b.dataset.wert;
  $$("button", gruppe).forEach(x => x.setAttribute("aria-pressed", x === b));
  shop();
}));

/* Warenkorb */
const KEY = "bruecke-ohl-korb";
let korb = {};
try { korb = JSON.parse(localStorage.getItem(KEY)) || {}; } catch {}
const wein = nr => WEINE.find(w => w[0] == nr && !w[8]);
Object.keys(korb).forEach(nr => { if (!wein(nr) || !(korb[nr] > 0)) delete korb[nr]; });
// Staffel laut Website; Zwischenmengen nächsthöhere Stufe, über 12 Flaschen mehrere Pakete
function versand(n) {
  if (!n) return 0;
  const stufe = r => r === 0 ? 0 : r <= 1 ? 6.5 : r <= 3 ? 8.5 : r <= 6 ? 12.5 : 16.5;
  return Math.floor(n / 12) * 16.5 + stufe(n % 12);
}
const dialog = $(".korb"), kasse = $(".kasse");
function rechne() {
  const posten = Object.entries(korb).map(([nr, n]) => ({ w: wein(nr), n }));
  const anzahl = posten.reduce((s, p) => s + p.n, 0);
  const ware = posten.reduce((s, p) => s + p.n * p.w[7], 0);
  const porto = kasse.elements.art.value === "abholung" ? 0 : versand(anzahl);
  return { posten, anzahl, ware, porto, gesamt: ware + porto };
}
const titel = w => [w[2], w[3], w[4]].filter(Boolean).join(" ");
function zeigKorb() {
  const r = rechne();
  $(".korb-zahl").textContent = r.anzahl;
  $(".korb-liste").innerHTML = r.posten.map(({ w, n }) => `<li><span>${titel(w)}<br><small>${euro(w[7])} je Flasche</small></span>
    <span class="menge"><button type="button" data-weniger="${w[0]}" aria-label="Eine weniger">−</button><b>${n}</b><button type="button" data-rein="${w[0]}" aria-label="Eine mehr">+</button></span></li>`).join("");
  $(".korb-leer").hidden = r.anzahl > 0;
  kasse.hidden = r.anzahl === 0;
  $("[data-ware]").textContent = euro(r.ware);
  $("[data-versand]").textContent = euro(r.porto);
  $("[data-gesamt]").textContent = euro(r.gesamt);
  const abholen = kasse.elements.art.value === "abholung";
  $("[data-adresse]").hidden = abholen;
  kasse.elements.adresse.required = !abholen;
  $(".ersatz").hidden = true;
  try { localStorage.setItem(KEY, JSON.stringify(korb)); } catch {}
}
document.addEventListener("click", e => {
  const rein = e.target.closest("[data-rein]"), weniger = e.target.closest("[data-weniger]");
  if (rein) {
    const nr = rein.dataset.rein;
    korb[nr] = Math.min((korb[nr] || 0) + 1, 120);
    zeigKorb();
    if (!dialog.open) { rein.textContent = `Im Warenkorb: ${korb[nr]}`; }
  }
  if (weniger) { const nr = weniger.dataset.weniger; if (--korb[nr] <= 0) delete korb[nr]; zeigKorb(); }
  if (e.target.closest("[data-korb-oeffnen]")) dialog.showModal();
  if (e.target.closest("[data-korb-zu]") || e.target === dialog) dialog.close();
});
kasse.addEventListener("change", e => { if (e.target.name === "art") zeigKorb(); });
const mailto = (betreff, text) => { location.href = `mailto:${MAIL}?subject=${encodeURIComponent(betreff)}&body=${encodeURIComponent(text)}`; };
kasse.addEventListener("submit", e => {
  e.preventDefault();
  const r = rechne(), f = kasse.elements, abholen = f.art.value === "abholung";
  const text = ["Hallo Weingut Brücke-Ohl,", "", "ich möchte bestellen:",
    ...r.posten.map(({ w, n }) => `${n} x Nr. ${w[0]} ${titel(w)} (${euro(w[7])})`), "",
    `Ware: ${euro(r.ware)}`, abholen ? "Abholung in Groß-Umstadt" : `Versand: ${euro(r.porto)}`, `Gesamt: ${euro(r.gesamt)}`, "",
    `Name: ${f.name.value}`, `E-Mail: ${f.email.value}`, ...(abholen ? [] : ["Lieferadresse:", f.adresse.value]), "", "Ich bin mindestens 18 Jahre alt."].join("\n");
  $(".ersatz textarea").value = text;
  $(".ersatz").hidden = false;
  mailto("Weinbestellung", text);
});
$("[data-kopieren]").addEventListener("click", async e => {
  const feld = $(".ersatz textarea");
  try { await navigator.clipboard.writeText(feld.value); e.target.textContent = "Kopiert"; }
  catch { feld.select(); e.target.textContent = "Markiert, bitte selbst kopieren"; }
});

/* Anfrage */
const anfrage = $(".anfrage");
anfrage.elements.datum.min = berlin().datum;
$$("[data-anlass]").forEach(a => a.addEventListener("click", () => { anfrage.elements.anlass.value = a.dataset.anlass; }));
anfrage.addEventListener("submit", e => {
  e.preventDefault();
  const f = anfrage.elements;
  mailto(`Anfrage: ${f.anlass.value}`, `Hallo Weingut Brücke-Ohl,\n\nwir interessieren uns für: ${f.anlass.value}\nWunschtermin: ${f.datum.value.split("-").reverse().join(".")}\nPersonen: ${f.personen.value}\nName: ${f.name.value}\nTelefon: ${f.telefon.value}\n\n${f.nachricht.value}`);
});

/* Menü und Film */
const menue = $(".menue-knopf");
menue.addEventListener("click", () => menue.setAttribute("aria-expanded", $("#nav").classList.toggle("auf")));
$("#nav").addEventListener("click", e => { if (e.target.tagName === "A") { $("#nav").classList.remove("auf"); menue.setAttribute("aria-expanded", false); } });
const film = $("video"), filmKnopf = $(".film-knopf");
const beschrifte = () => { filmKnopf.textContent = film.paused ? "Film abspielen" : "Film anhalten"; };
film.addEventListener("play", beschrifte);
film.addEventListener("pause", beschrifte);
filmKnopf.addEventListener("click", () => film.paused ? film.play() : film.pause());
if (matchMedia("(prefers-reduced-motion: reduce)").matches) { film.removeAttribute("autoplay"); film.pause(); beschrifte(); }

status(); setInterval(status, 60000);
termine(); shop(); zeigKorb();
