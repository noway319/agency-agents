// Sortiment und Termine. Stand: Website des Weinguts, Dezember 2026. Hier pflegen.
// [Nr, Art, Name, Jahrgang, Geschmack, Lage, Liter, Preis, ausgetrunken]
const WEINE = [
  [1,"weiss","Grüner Silvaner",2025,"trocken","Herrnberg",1,6.8],
  [2,"weiss","Weißer Riesling",2023,"trocken","Stachelberg",1,6.8],
  [3,"weiss","Weißer Riesling",2023,"feinherb","Steingerück",1,6.8],
  [4,"weiss","Weißer Riesling",2025,"mild","Steingerück",1,6.8],
  [5,"weiss","Müller-Thurgau",2025,"feinherb","Stachelberg",1,6.8],
  [6,"weiss","Chardonnay Kabinett",2025,"trocken","Hessische Bergstraße",0.75,8.8],
  [7,"weiss","Weißburgunder Kabinett",2025,"trocken","Herrnberg",0.75,8.8],
  [8,"weiss","Riesling Kabinett",2023,"trocken","Steingerück",0.75,7.8],
  [9,"weiss","Riesling Kabinett",2025,"feinherb","Steingerück",0.75,7.8],
  [10,"weiss","Grauburgunder Kabinett",2025,"trocken","Herrnberg",0.75,8.8,true],
  [11,"weiss","Auxerrois Kabinett",2025,"feinherb","Herrnberg",0.75,8.8],
  [12,"weiss","Sauvignon Blanc Kabinett",2025,"trocken","Steingerück",0.75,9.8,true],
  [13,"weiss","Riesling Spätlese",2025,"mild","Steingerück",0.75,7.8],
  [14,"weiss","Gewürztraminer Spätlese",2025,"mild","Steingerück",0.75,7.8],
  [15,"weiss","Riesling & Traminer",2025,"feinherb","Steingerück",0.75,7.8],
  [17,"rose","Spätburgunder Rosé",2025,"trocken","Herrnberg",0.75,7.8],
  [18,"rose","Blanc de Noir",2025,"trocken","Herrnberg",0.75,9.8],
  [19,"rot","Blauer Spätburgunder",2025,"trocken","Herrnberg",0.75,9.8],
  [20,"rot","St. Laurent",2025,"trocken","Herrnberg",0.75,9.8],
  [21,"rot","Regent",2023,"trocken","Steingerück",0.75,9.8],
  [23,"sekt","Riesling Sekt, Flaschengärung",2023,"brut","Steingerück",0.75,15.9],
  [24,"sekt","Riesling Sekt, Flaschengärung",2023,"trocken","Steingerück",0.75,15.5],
  [25,"sekt","Umperlo Secco weiß",null,"trocken","Perlwein mit zugesetzter Kohlensäure",0.75,8.8],
  [26,"sekt","Umperlo Secco rosé",null,"trocken","Perlwein mit zugesetzter Kohlensäure",0.75,8.8],
  [27,"brand","Branntwein aus Rieslinghefe",null,"","",0.5,16],
  [28,"brand","Branntwein aus Spätburgunderhefe",null,"","",0.5,19],
  [29,"brand","Branntwein aus Gewürztraminer-Trester",null,"","",0.5,22]
];

// Abweichende Öffnungszeiten der Wein-Zeit: Datum -> [[von, bis], ...], leer = geschlossen
const SONDERZEITEN = {
  "2026-12-24":[[10,13]], "2026-12-25":[], "2026-12-26":[],
  "2026-12-27":[[16,21]], "2026-12-28":[[16,21]], "2026-12-29":[[16,21]], "2026-12-30":[[16,21]],
  "2026-12-31":[[11,13],[21,26]],
  "2027-12-20":[[15,18]], "2027-01-01":[], "2027-01-02":[], "2027-01-03":[], "2027-01-04":[],
  // Ostern sowie Sonn- und Feiertage im Mai und Juni ab 14 Uhr (Ende wie sonntags angenommen)
  ...Object.fromEntries(["03-28","03-29","05-02","05-06","05-09","05-16","05-17","05-23","05-27","05-30","06-06","06-13","06-20","06-27"].map(t => ["2027-" + t, [[14,21]]]))
};

// [letzter Tag (zum Ausblenden), angezeigtes Datum, Titel, Hinweis]
const TERMINE = [
  ["2026-12-24","24. Dezember","Anstoßen auf die Weihnacht","Wein-Zeit 10 bis 13 Uhr. An den Weihnachtstagen geschlossen."],
  ["2026-12-30","27. bis 30. Dezember","Zwischen den Jahren","Wein-Zeit täglich 16 bis 21 Uhr."],
  ["2026-12-31","31. Dezember","Silvester","11 bis 13 Uhr aufs alte Jahr, 21 bis 2 Uhr aufs neue."],
  ["2027-01-04","1. bis 4. Januar","Winterpause","Ab 5. Januar sind wir wieder da."],
  ["2027-01-18","Mo, 18. Januar","Quizabend in der Wein-Zeit","Einlass 18 Uhr, Beginn 19 Uhr. Karten in der Bücherkiste."],
  ["2027-03-01","Mo, 1. März","Quizabend in der Wein-Zeit","Einlass 18 Uhr, Beginn 19 Uhr."],
  ["2027-03-29","Ostern, 28. und 29. März","Osteröffnung","Wein-Zeit ab 14 Uhr."],
  ["2027-04-24","Sa, 24. April","Umstädter Nacht","Marktplatz Groß-Umstadt."],
  ["2027-06-27","26. und 27. Juni","Johannisfest","Marktplatz Groß-Umstadt."],
  ["2027-06-30","Mai und Juni","Sonn- und Feiertage","Wein-Zeit schon ab 14 Uhr."],
  ["2027-07-04","So, 4. Juli","Jazz Day","Live-Musik mit Jerry Ree Lewis ab 14 Uhr in der Wein-Zeit."],
  ["2027-07-31","30. und 31. Juli","Rebenfest","In der Lage Herrnberg."],
  ["2027-08-10","Di, 10. August","St. Laurentiusfest","Hochzeitswiese am Farmerhaus, Lage Herrnberg."],
  ["2027-09-20","17. bis 20. September","79. Groß-Umstädter Winzerfest","Wein- und Sektstand, täglich ab 18 Uhr Livemusik."],
  ["2027-11-06","Sa, 6. November","Letzte Bütt","Marktplatz Groß-Umstadt."],
  ["2027-11-19","Fr, 19. November","Umstadt ein Gedicht","Glühwein in der Wein-Zeit."],
  ["2027-12-06","Mo, 6. Dezember","Nikolausparty","In der Wein-Zeit."],
  ["2027-12-12","10. bis 12. Dezember","Umstädter Adventsmarkt","Marktplatz Groß-Umstadt."],
  ["2027-12-19","So, 19. Dezember","Umstädter Lichterfahrt","Geschmückte Einsatzfahrzeuge ziehen durch die Stadt."],
  ["2027-12-20","Mo, 20. Dezember","Weinverkauf vor Weihnachten","Wein-Zeit 15 bis 18 Uhr."]
];
