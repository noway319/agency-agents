"use strict";
// Version 2: große Flaschen, Wein-Finder, Laufband, Schrift, die auf den Zeiger reagiert
const TON = { weiss: ["#2f4a1c", "#f4f0c0"], rose: ["#e8708f", "#fff0f3"], rot: ["#2a0713", "#f6d3c8"], sekt: ["#0f2b22", "#ffd45c"], brand: ["#bfe3e0", "#fff"] };
window.flasche = function ([nr, art, name, jahr]) {
  const [glas, etikett] = TON[art];
  const form = art === "brand" ? "M42 40h26v42q32 12 32 40v190q0 12-12 12H22q-12 0-12-12V122q0-28 32-40z"
    : art === "sekt" ? "M40 6h30v84c0 24 30 34 30 72v150q0 12-12 12H22q-12 0-12-12V162c0-38 30-48 30-72z"
    : "M42 6h26v100c0 22 24 30 24 62v144q0 12-12 12H30q-12 0-12-12V168c0-32 24-40 24-62z";
  const kurz = name.replace(/ (Kabinett|Spätlese)$|, Flaschengärung$/, "").replace("Branntwein aus ", "").split(" ");
  const zeilen = kurz.length > 1 ? [kurz.slice(0, -1).join(" "), kurz.at(-1)] : kurz;
  return `<svg viewBox="0 0 110 330" data-art="${art}" aria-hidden="true"><path d="${form}" fill="${glas}"/>
  <path d="M26 180v120" stroke="#fff" stroke-opacity=".28" stroke-width="7" stroke-linecap="round"/>
  <rect x="39" y="${art === "brand" ? 34 : 4}" width="32" height="44" rx="5" fill="${art === "sekt" ? "#ffc53d" : "#ff4a1c"}"/>
  <rect x="${art === "brand" ? 10 : art === "sekt" ? 10 : 18}" y="190" width="${art === "rot" || art === "weiss" || art === "rose" ? 74 : 90}" height="94" fill="${etikett}"/>
  <g text-anchor="middle" fill="#140a12" transform="translate(55 0)"><text y="208" font-size="9" font-weight="700">BRÜCKE-OHL</text>
  ${zeilen.map((z, i) => `<text y="${232 + i * 15}" font-size="${z.length > 11 ? 9 : 13}" font-weight="800">${z}</text>`).join("")}
  <text y="275" font-size="11">${jahr ?? "Nr. " + nr}</text></g></svg>`;
};
shop();

const finder = document.querySelector(".finder"), wahl = {};
finder.addEventListener("click", e => {
  const b = e.target.closest("fieldset button"); if (!b) return;
  const set = b.parentElement;
  wahl[set.dataset.frage] = b.dataset.wert;
  set.querySelectorAll("button").forEach(x => x.setAttribute("aria-pressed", x === b));
  if (Object.keys(wahl).length < 3) return;
  // Art muss passen; Geschmack und Anlass geben Punkte
  const punkte = w => (w[4] === wahl.geschmack || (wahl.geschmack === "trocken" && w[4] === "brut") ? 4 : 0)
    + ((wahl.anlass === "alltag") === (w[7] < 9) ? 1 : 0);
  const passend = WEINE.filter(w => w[1] === wahl.art && !w[8]).sort((a, b) => punkte(b) - punkte(a)).slice(0, 3);
  const exakt = punkte(passend[0]) >= 4;
  document.querySelector(".ergebnis").innerHTML = `<p>${exakt ? "Deine Treffer:" : "Genau so haben wir ihn nicht. Am nächsten dran:"}</p><ul>${passend.map(w =>
    `<li>${flasche(w)}<h3>${w[2]}</h3><p>${[w[3], w[4]].filter(Boolean).join(" ")}<br>${euro(w[7])}</p><button type="button" class="knopf" data-rein="${w[0]}">In den Korb</button></li>`).join("")}</ul>`;
});

document.querySelector(".regal").innerHTML = [WEINE.find(w => w[0] === 17), WEINE.find(w => w[0] === 23), WEINE.find(w => w[0] === 20)].map(flasche).join("");
const band = "Riesling ✺ Silvaner ✺ Spätburgunder ✺ St. Laurent ✺ Gewürztraminer ✺ Auxerrois ✺ Winzersekt ✺ Umperlo ✺ ";
document.querySelector(".laufband p").textContent = band.repeat(4);

if (!matchMedia("(prefers-reduced-motion: reduce)").matches) {
  const titel = document.querySelector("h1");
  document.querySelector(".held").addEventListener("pointermove", e => {
    titel.style.setProperty("--breite", 75 + (e.clientX / innerWidth) * 25);
    document.querySelector(".regal").style.setProperty("--kipp", ((e.clientX / innerWidth) - .5) * 14 + "deg");
  });
}

// Die 6er-Kiste füllt sich mit jeder Flasche
const kiste = document.createElement("button");
kiste.type = "button"; kiste.className = "kiste"; kiste.setAttribute("data-korb-oeffnen", "");
document.body.append(kiste);
function zeigKiste() {
  const flaschen = Object.entries(korb).flatMap(([nr, n]) => Array(n).fill(WEINE.find(w => w[0] == nr)));
  const n = flaschen.length, rest = n % 6, voll = n && !rest, drin = voll ? 6 : rest;
  kiste.hidden = !n;
  kiste.innerHTML = `<span class="faecher">${Array.from({ length: 6 }, (_, i) => `<i${i < drin ? ` style="background:${TON[flaschen[n - drin + i][1]][0]}"` : ""}></i>`).join("")}</span>
    <span>${voll ? "Kiste voll. Zum Korb" : `Noch ${6 - rest} bis zur 6er-Kiste`}</span>`;
}
document.addEventListener("click", zeigKiste);
zeigKiste();
