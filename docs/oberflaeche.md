# Eigenschaften der Oberfläche

Stand: Version 0.5.0. Alle Eigenschaften des Geländes, die ein Rover oder ein LiDAR bemerkt: wie sie erzeugt werden, woher die Zahlen kommen und wie gut sie zum Mars passen.

Herkunft der Angaben:

- **gemessen**: aus Höhenmodellen des Mars
- **Literatur**: aus einer Veröffentlichung, Nummer im Quellenverzeichnis
- **Annahme**: plausibel gewählt, nicht belegt

Naturgrößen stehen in Metern auf dem Mars, Größen des Rovers und der Simulation in Metern im Modell. Im Standardmaßstab 1:5 sind 10 cm auf dem Mars 2 cm im Modell. Einstellbare Werte stehen mit dem Namen der Option dabei, Bereiche und Voreinstellungen in [parameters.md](parameters.md). Das Rechenverfahren beschreibt [method.md](method.md).

## 1. Übersicht

| Eigenschaft | Herkunft | Übereinstimmung mit dem Mars |
|---|---|---|
| Höhen über etwa 4 m Breite, Ort mit HiRISE-Modell | gemessen [1] | gemessene Form |
| Höhe und Hangneigung, jeder andere Ort | gemessen, 200-m-Raster [2] | Mittel über einige hundert Meter, Einzelformen unbekannt |
| Relief von 4 bis 64 m, erzeugt | Statistik aus 720 HiRISE-Fenstern [1] | 87 bis 98 % der Gelände im Bereich echter Fenster |
| Relief unter 4 m | Potenzgesetz fortgesetzt | nicht überprüft |
| Größenverteilung der Steine | Literatur [3] | Formel an Landestellen bestimmt |
| Höhe der Steine über dem Boden | Annahme | im Mittel ein Drittel zu niedrig, siehe 3.2 |
| Tiefe frischer Krater | Literatur [5] | passend |
| Zahl und Abnutzung der Krater | Annahme | nicht überprüft |
| Abstand der Sandrippel | Literatur [6] | passend |
| Form der Sandrippel | Annahme | Leeseite zu flach, höchstens 13° statt 30° |
| Anteil von Sand, Fels und weichem Sand | Annahme | örtlich sehr verschieden, frei wählbar |
| Platten und Geländestufen | Annahme | nur dem Aussehen nach |
| Reibung | Annahme | fester Boden eher zu griffig, siehe 4.1 |
| Einsinken der Räder | fehlt | auf dem Mars vorhanden |

## 2. Große Formen

### 2.1 Erzeugtes Gelände

Das Relief ist eine Summe aus 12 glatten Zufallsschichten. Die Stützstellen der gröbsten liegen 128 m auseinander, die jeder weiteren halb so weit, bis 6 cm. Die Höhe jeder Schicht folgt aus einem Leistungsspektrum. Es wird aus den Spektren echter Fenster gezogen: Mittelwert plus drei Hauptabweichungen mit zufälligen Gewichten, begrenzt auf zwei Standardabweichungen.

- Fenster: 720 Stück zu 256 × 256 m aus 18 HiRISE-Modellen in Jezero und Gale. 240 davon wurden nicht zum Anpassen verwendet.
- Unter 5 m Wellenlänge sind HiRISE-Modelle geglättet. Dort läuft das Spektrum als Potenzgesetz weiter.
- Die mittlere Neigung stammt aus einem echten Fenster mit ähnlicher Rauheit, die Richtung ist zufällig. Über größere Strecken wird daraus ein Hügelland mit 2,5 km Wellenlänge, damit das Gelände nicht endlos steigt (Annahme).
- `relief` streckt alle Höhen. 1 entspricht den gemessenen Fenstern.

Abweichung: Erzeugtes Gelände ist zu symmetrisch. Die Schiefe der Höhenverteilung liegt zwischen −0,27 und 0,51, in echten Fenstern zwischen −0,80 und 1,32 (5 bis 95 %, Jezero). Täler, Dünen, Rinnen und große Schichtstufen fehlen.

### 2.2 Ort mit HiRISE-Modell

Die gemessenen Höhen bleiben ab etwa 4 m Breite erhalten. Kleinere Wellen werden ergänzt, ihre Stärke setzt das Potenzgesetz fort, das der Ort selbst zwischen 5 und 30 m zeigt. Krater und Geländestufen werden nicht hinzugefügt. Steine, Sand, Platten und Rippel sind auch hier erzeugt: Ihre Lage hat nichts mit den wirklichen Steinen des Ortes zu tun.

### 2.3 Jeder andere Ort

Höhe und Neigung kommen aus dem globalen Modell (Raster 200 m). Die Rauheit wird aus der Neigung geschätzt: In den echten Fenstern gilt log P = a + b log s, steile Orte sind rauer. Die Streuung der Fenster um diese Gerade wird mitgezogen. Neigungen außerhalb der mittleren 96 % der Fenster zählen wie der nächste Rand dieses Bereichs.

Das Ergebnis ist ein mögliches Gelände mit der richtigen Neigung, keine Rekonstruktion. Krater unter etwa 700 m sind zufällig verteilt. Die Rauheit stammt aus Jezero und Gale. Für junge Lava (Olympus Mons), Polgebiete und Staubgebiete ist sie eine Übertragung ohne Beleg.

### 2.4 Rand eines HiRISE-Modells

Beide Höhenmodelle weichen um bis zu einige zehn Meter voneinander ab. Der Unterschied wird am Rand übernommen und klingt über 3 km ab. Der Übergang von gemessener zu geschätzter Form ist 250 m breit, die äußersten 80 m des Modells zählen nicht zur Bestimmung des Unterschieds. In diesem Streifen und in den 3 km dahinter ist die Höhe eine Mischung, keine Messung. `truth.npz` enthält für jeden Punkt, ob er gemessen, interpoliert oder modelliert ist.

## 3. Kleine Formen

### 3.1 Steine: Anzahl und Größe

Anteil der Fläche, den Steine ab dem Durchmesser D bedecken [3]:

F(D) = k · exp(−(1,79 + 0,152 / k) · D)

| Landestelle | k [4] |
|---|---|
| Phoenix | 2 % |
| InSight | 3 % |
| Spirit, Landestelle | 5 % |
| Viking 1 | 7 % |
| Viking 2 | 16 % |
| Pathfinder | 19 % |

Voreingestellt sind 7 % (`rocks`), also ein Gelände wie bei Viking 1.

- Erzeugt werden nur Steine von 0,2 bis 3 m (`rock_min`, `rock_max`). Bei k = 7 % decken sie nach der Formel 3,2 % der Fläche. Kleinere Steine erscheinen nur als Farbflecken. **Der Boden zwischen den Steinen ist deshalb glatter als auf dem Mars.**
- An den Landestellen wurden weniger große Steine gezählt, als die Formel angibt. Das liegt vor allem an den kleinen untersuchten Flächen [4].
- Steile Felskanten zählen zum Anteil k und verringern die Zahl der Steine.

### 3.2 Steine: Form und Lage

| Größe | Wert | Herkunft |
|---|---|---|
| Formen | je 24 kantige, flache und runde Körper, bei `angular` = 0,7 im Verhältnis 49 : 21 : 30 | Annahme |
| Höhe durch Durchmesser, ganzer Stein | kantig 0,62, flach 0,28, rund 0,55, jeweils mal 0,75 bis 1,30 | Annahme |
| Anteil unter der Oberfläche | 35 % ± 15 % (`burial`), mindestens 8 % | Annahme |
| Verkippung | etwa 9° (Standardabweichung) | Annahme |

Vergleich mit 81 Steinen von 0,12 bis 0,78 m Durchmesser bei InSight ([4], Tabelle 2):

| Sichtbare Höhe durch Durchmesser | InSight | Generator |
|---|---|---|
| Mittelwert | 0,61 | 0,41 |
| 5 bis 95 % | 0,32 bis 0,88 | 0,19 bis 0,65 |

**Die Steine ragen im Mittel um ein Drittel zu wenig heraus.** Eine Stufe von 30 cm (Grenze des Rovers) erreicht ein mittlerer Stein im Generator ab 73 cm Durchmesser, bei InSight ab 49 cm. In der Tabelle stehen allerdings nur Steine, die vom Lander aus auffielen, flache fehlen darin vermutlich. Mit `burial` = 0,1 steigt der Mittelwert im Generator auf 0,54.

Weitere Unterschiede:

- Alle Steine sind konvex. Löcher, Überhänge und Bruchstücke, die aneinander lehnen, gibt es nicht.
- Steine liegen fest. Sie rollen, kippen und verschieben sich nicht, auch nicht unter den Rädern.
- Steine liegen auch auf Hängen, von denen sie auf dem Mars abrollen würden.

### 3.3 Steine: Verteilung

Dichte auf festem Boden 1, auf Sand 0,25. Dazu kommen Zuschläge am Fuß von Stufen, am Rand von Kratern und auf Fels, außerdem Flecken von etwa 18 m Größe. Die Richtung ist belegt [4], die Stärke (`clustering`) ist eine Annahme. An echten und geschätzten Orten sammeln sich Steine unterhalb von Hängen über 18°. Hinter 60 % der Steine über 0,5 m liegt eine Sandfahne, 0,1 D hoch und 2 D lang, in Windrichtung (Annahme).

### 3.4 Krater

| Größe | Wert | Herkunft |
|---|---|---|
| Durchmesser | 3 bis 720 m, Zahl über D proportional zu D⁻² | Annahme |
| Häufigkeit | 1 pro Hektar über 5 m (`craters`) | Annahme |
| Tiefe | D · (0,19 · (1 − w)^1,5 + 0,011) | frisch 0,2 D [5], eingeebnet 0,01 D [7] |
| Abnutzung w | im Mittel 0,69 bei `crater_wear` = 0,75, breit gestreut | Annahme |
| Höhe des Randes | 0,04 D · (1 − w)² | Annahme |
| Umriss | rund mit fünf zufälligen Wellen | Annahme |

Ein mittlerer Krater ist damit 0,04 D tief, bei 10 m Durchmesser also 45 cm. Auswurfdecken, Strahlen und Ketten von Sekundärkratern fehlen.

### 3.5 Geländestufen

Hänge werden zu Treppen, wie wenn harte Schichten langsamer abgetragen werden als weiche. Schichtdicke `ledge` · (0,4 + 1,2 · `hazards`), im Standard 1,5 m, örtlich um ein Viertel schwankend. Die Stufe selbst nimmt nur 3,5 % der Schicht ein und ist deshalb sehr steil. Im Standard ist etwa die Hälfte der Hänge betroffen. Alles daran ist eine Annahme, nur in erzeugtem Gelände vorhanden.

### 3.6 Felsplatten

Fels tritt dort hervor, wo er über eine geglättete Decke ragt (`bedrock` = 30 % der sandfreien Fläche). Er ist in Platten von im Mittel 1,3 m zerlegt (`slab_size`). Jede Platte ist eben, folgt dem Hang zu 60 % und ist zusätzlich um etwa 2,5° gekippt und um 3,5 cm gehoben oder gesenkt (Standardabweichungen). Dazwischen liegen 14 cm tiefe Risse. Alles Annahmen nach dem Aussehen von Plattenflächen.

**Die Risse sind mit 7 cm schmaler als das Raster (10 cm).** Ob ein Riss tief oder flach erscheint, hängt daher vom Zufall der Gitterpunkte ab, und schräg verlaufende Kanten werden gezackt. An steilen Hängen fällt das als Reihe kleiner Spitzen auf. Das ist ein Fehler der Darstellung und keine Eigenschaft des Mars. Betroffen ist etwa 1 % der Felsfläche (steiler als 60° zwischen Nachbarpunkten).

### 3.7 Sand und Rippel

Sand füllt Mulden bis zu einem geglätteten Niveau, bis der gewünschte Anteil erreicht ist (`sand` = 35 %, Annahme). Darauf liegen Rippel quer zum Wind:

| Größe | Generator | Mars |
|---|---|---|
| Abstand | 2,6 m | große Rippel 1 bis 5 m [6, 8], zwischen 0,2 und 0,8 m keine [6] |
| Höhe | 8 bis 16 cm (`ripple_height` = 0,06) | Höhe durch Abstand bei Rippeln und Dünen allgemein 0,01 bis 0,1 [8] |
| Neigung der Leeseite | bei voller Höhe im Mittel 9°, höchstens 13° | etwa 30°, der Schüttwinkel [8] |
| kleine Rippel obenauf | fehlen, unter dem Raster | 5 bis 12 cm Abstand [8] |

**Echte große Rippel haben eine deutlich steilere Leeseite.** Rippelfelder sind im Generator daher leichter zu überqueren. Die Windrichtung (`wind`) ist überall gleich, auch hinter Hügeln und in Kratern. Dünen gibt es nur, wo sie im Höhenmodell stehen.

### 3.8 Weicher Sand

30 % des Sandes (`soft`), zuerst der tiefste, gelten als weich, im Standard 11 % der Gesamtfläche. Weicher Sand sieht aus wie fester und hat dieselbe Form. Mit LiDAR oder Kamera ist er nicht zu erkennen. Seine Wirkung steht in 4.1.

## 4. Physik

### 4.1 Boden und Reifen

| Größe | Wert | Mars |
|---|---|---|
| Reibungszahl fester Boden und Steine | 0,9, entspricht 42° | innerer Reibungswinkel des Regoliths 30 bis 37° [9], also 0,58 bis 0,75 |
| Reibungszahl weicher Sand | 0,35, entspricht 19° | Annahme für starken Schlupf |
| Einsinken | keines | vorhanden |
| Zusammenhalt (Kohäsion) | keiner | 0 bis 2 kPa [9] |

- Der Boden ist starr. Räder sinken nicht ein, graben sich nicht fest und hinterlassen keine Spuren. Ein Rover kann rutschen, aber nicht wie auf dem Mars stecken bleiben.
- Auf losem Boden begrenzt die Scherfestigkeit des Bodens den Vortrieb, nicht die Reibung zwischen Reifen und Fels. **Mit 0,9 ist fester Boden für Regolith eher zu griffig.**
- Der steilste Hang ohne Rutschen folgt aus tan α = μ. Er hängt weder von der Schwerkraft noch vom Maßstab ab: 42° auf festem Boden, 19° auf weichem Sand, 30 bis 37° mit den Messwerten vom Mars.
- Loser Boden ist auf dem Mars nicht steiler als sein Schüttwinkel. Der Generator begrenzt die Neigung nicht. Im Standardgelände sind 0,6 bis 0,7 % der Regolithfläche steiler als 35°, vor allem an Kanten, an einem Hang des Olympus Mons 1,7 %.
- Die Reibungszahlen stehen in `world.sdf` und lassen sich dort je Kollisionsnetz ändern (`firm`, `soft`, `rocks`).

### 4.2 Schwerkraft und Maßstab

Voreingestellt ist Erdschwerkraft, weil der Modellrover auf der Erde fährt. `--mars-gravity` setzt 3,72 m/s².

Zeit und Schwerkraft werden nicht mitskaliert. Bewegungen sind vergleichbar, wenn die Froude-Zahl v² / (g · L) gleich ist. Ein Modell 1:5 unter Erdschwerkraft mit der Geschwindigkeit v entspricht deshalb auf dem Mars

v · √(5 · 3,72 / 9,81) = 1,38 · v.

0,5 m/s im Modell entsprechen 0,7 m/s auf dem Mars. Perseverance fährt höchstens 152 m/h, das sind 0,04 m/s [10]. Der Modellrover ist im Verhältnis also viel schneller, Schwingen und Springen spielen bei ihm eine größere Rolle.

### 4.3 LiDAR und Licht

- Das LiDAR sieht nur die Form. Staub in der Luft, Sonnenlicht, Reflexionsgrad und Mehrfachechos werden nicht nachgebildet.
- Im Maßstab 1:5 entspricht eine Reichweite von 40 m auf dem Mars 200 m und ein Rauschen von 2 cm entspricht 10 cm. Reichweite und Rauschen des Sensors schrumpfen nicht mit, das Verhältnis zu den Hindernissen muss mit angegeben werden.
- Die Farben dienen der Orientierung und sind nicht kalibriert. In Gazebo gibt es keine Schatten.

### 4.4 Testfahrt im Browser

Eigene Rechnung mit 480 Schritten pro Sekunde, für Vorführungen gedacht. Messreihen gehören in Gazebo.

| Größe | Wert | Herkunft |
|---|---|---|
| Masse | 5,6 kg | Gazebo-Modell |
| Federrate je Rad | 132 N/m | zwei Dämpfer zu 80 g/mm, Übersetzung 0,29 |
| Dämpfung, Motormoment (0,4 Nm je Rad) | | Annahme |
| Rollwiderstand auf weichem Sand | 0,36 der Radlast | Annahme |
| Schwerkraft | 9,81 m/s² | |
| LiDAR | 40 m, 200 000 Punkte pro Sekunde, −52 bis 7°, Rauschen 2 cm | Annahme nach Livox Mid-360 |

## 5. Raster und Export

- Punktabstand 2 cm im Modell, 10 cm auf dem Mars (`res`). Kleinere Formen gibt es nicht.
- Der Boden ist ein Höhenfeld: zu jedem Punkt eine Höhe, keine Überhänge und Höhlen. Steine ab 40 cm (8 cm im Modell) sind eigene Körper, kleinere sind Teil des Bodens.
- **Das Bodennetz hat höchstens 1001 × 1001 Punkte, beim Speichern auf der Webseite 601 × 601.** Bei 20 m Kantenlänge sind das 2 cm Abstand, bei 30 m 3 cm, bei 100 m 10 cm. Kleine Steine und Rippel verlieren in großen Geländen ihre Form. Der Fehler steht in `report.json`. Die Wahrheitskarte wird immer mit dem vollen Raster berechnet.
- Der Rand des Geländes hat unsichtbare Wände, die Räder aufhalten. Das LiDAR sieht sie nicht.

## 6. Befahrbarkeit

Die Wahrheitskarte folgt aus den fertigen Höhen, nicht aus den Einstellungen.

| Klasse | Bedingung im Standard |
|---|---|
| unpassierbar | Stufe über 6 cm (`step_limit`) oder Neigung über 20° (`slope_limit`) |
| riskant | Stufe über 3,6 cm, Neigung über 14° oder weicher Sand |
| sicher | alles andere |

- Eine Stufe ist der größte Höhenunterschied in einem Feld aus 3 × 3 Punkten, also auf 4 cm Länge. **Ein Hindernis, das flacher als etwa 50° ansteigt, gilt deshalb nicht als Stufe**, auch wenn es höher als 6 cm ist.
- Die Neigung wird über etwa die halbe Länge des Rovers gemittelt. Einzelne Steine gehen darin unter.
- Beide Grenzen sind Annahmen. 6 cm entsprechen auf dem Mars 30 cm. Zum Vergleich: AutoNav von Perseverance lässt ein Rad höchstens 35 cm absacken [11], geplant werden Wege mit höchstens 30° Neigung [10].

## 7. Gemessene Werte im Standardgelände

20 Gelände mit den Voreinstellungen, 30 × 30 m im Modell, Seed 1 bis 10 in Jezero und in Gale. Ein Gelände (Gale, Seed 3) liegt an einem Steilhang und steht gesondert.

| Größe | 19 Gelände | Steilhang |
|---|---|---|
| Höhenunterschied im Gelände | 0,5 bis 3,7 m | 8,4 m |
| Neigung, Median | 2,3 bis 5,9° | 14,6° |
| Neigung, 95 % der Fläche darunter | 6,7 bis 11,0° | 23,6° |
| Höhendifferenz auf 40 cm, quadratisches Mittel | 2,0 bis 3,4 cm | 10,5 cm |
| Sand | 36 bis 38 % | 35 % |
| Fels | 9 bis 18 % | 16 % |
| Steine | 2,6 bis 2,8 % | 2,3 % |
| Steine ab 40 cm Durchmesser (Mars) | 1084 bis 1211 | 1005 |
| riskant | 12,6 bis 14,0 % | 44,4 % |
| unpassierbar | 0,4 bis 0,6 % | 15,8 % |

- **Das Standardgelände ist leicht.** Unpassierbar sind fast nur einzelne Steine, riskant ist vor allem der weiche Sand. Für schwere Gelände `rocks`, `relief` und `hazards` erhöhen oder einen steilen Ort wählen.
- Sand, Fels und Steine haben in jedem Gelände fast denselben Anteil, weil die Schwellen darauf eingestellt werden. Auf dem Mars schwanken sie stark. Mehrere Seeds mit gleichen Einstellungen zeigen also nur die Streuung durch die Anordnung, nicht die Vielfalt der Marsoberfläche.

## 8. Auffälligkeiten

| Beobachtung | Ursache | Auf dem Mars |
|---|---|---|
| Reihen kleiner Spitzen auf hellem Fels | Risse schmaler als das Raster (3.6) | nein |
| glatter Boden zwischen den Steinen | keine Steine unter 20 cm (3.1) | nein |
| kantige Steine mit wenigen Flächen, ähnliche Formen | 72 Grundformen, konvex (3.2) | vereinfacht |
| Rippel überall gleich ausgerichtet | eine Windrichtung (3.7) | nur über kleine Gebiete |
| dunkle Sandflächen mit scharfem Rand am Hang | Sand folgt dem geglätteten Hang (3.7) | Sand ja, auf steilen Hängen selten |
| gleiche Platten und Rippel auf Lava wie in Jezero | kleine Formen überall nach denselben Regeln (2.3) | nein |
| ferne Landschaft ohne Steine und Sand | Raster über 3,3 m lassen sie weg | nur Darstellung |
| Hügelland mit regelmäßiger Wellenlänge um ein erzeugtes Gelände | Fortsetzung der Neigung (2.1) | nein |

## 9. Folgen für die Ergebnisse

Überlegungen aus den Unterschieden oben, keine Messergebnisse.

| Unterschied | Fahren | LiDAR-SLAM und Karte |
|---|---|---|
| Steine zu niedrig | weniger Hindernisse | weniger verdeckte Bereiche |
| keine Steine unter 20 cm | ruhigere Fahrt | glatter Boden, weniger Rauschen in der Karte |
| Leeseite der Rippel zu flach | weniger Rutschen | schwächere Merkmale auf Sand |
| kein Einsinken, hohe Reibung | weniger Schlupf, Radodometrie zu genau | bessere Startschätzung als in Wirklichkeit |
| starre Oberfläche | keine Spuren | Karte bleibt gültig, wo der Rover schon war |
| kein Staub, gleicher Reflexionsgrad | | mehr gültige Messungen |
| Rauschen nicht mitskaliert | | Unsicherheit im Verhältnis zu Hindernissen fünfmal so groß wie bei einem großen Rover mit demselben Sensor |

Die meisten Unterschiede machen die Aufgabe leichter als auf dem Mars. Ein Verfahren, das im Generator scheitert, scheitert dort vermutlich auch. Der umgekehrte Schluss gilt nicht. Vergleiche zwischen Verfahren auf denselben Geländen sind davon weniger betroffen als absolute Erfolgsquoten.

Prüfen lässt sich der Einfluss mit je einer Vergleichsreihe:

- Reibung auf festem Boden 0,6 statt 0,9
- `burial` 0,1 statt 0,35
- `hazards` 0,5 und 1
- `step_limit` und `slope_limit` am echten Rover gemessen

## 10. Vorgehen

1. Höhenmodelle ausgewählt, 720 Fenster ausgeschnitten, 240 davon aus sechs eigenen Modellen zurückgelegt.
2. Aus den übrigen 480 Fenstern Leistungsspektren, Neigungen und ihren Zusammenhang bestimmt.
3. Relief aus den Spektren erzeugt oder aus dem Höhenmodell übernommen.
4. Kleine Formen in fester Reihenfolge aufgesetzt: Stufen, Krater, Fels, Sand, Steine. An echten Orten wird die Form über 4 m danach wieder auf die Messung zurückgeführt.
5. Schwellen so eingestellt, dass die gewünschten Anteile von Sand, Fels und Steinen erreicht werden.
6. Befahrbarkeit aus den fertigen Höhen berechnet.
7. 60 Gelände je Region mit echten Fenstern verglichen, auch mit den zurückgelegten: Höhendifferenzen über 4 bis 64 m, Gesamtrelief und Schiefe.

| Region | im 95-%-Bereich der echten Fenster | Tabelle |
|---|---|---|
| Jezero | 92 bis 98 % | [validation_jezero.md](validation_jezero.md) |
| Gale | 87 bis 98 % | [validation_gale.md](validation_gale.md) |

Bei perfekter Übereinstimmung wären es 95 %. Unter 4 m wurde nichts mit Messungen verglichen, außer der Höhe der Steine (3.2) und der Form der Rippel (3.7).

Jedes Gelände lässt sich wiederholen: Gleiche Version, gleicher Seed und gleiche Einstellungen ergeben dieselbe Oberfläche. `report.json` enthält alle Einstellungen, die Annahmen und die Quellen.

## Quellen

1. NASA / USGS: Released HiRISE Digital Terrain Models. https://doi.org/10.5066/P9VQTS7V
2. Fergason, R. L., Hare, T. M. & Laura, J. (2018): HRSC and MOLA Blended Digital Elevation Model at 200m v2. Astrogeology PDS Annex, U.S. Geological Survey.
3. Golombek, M. & Rapp, D. (1997): Size-frequency distributions of rocks on Mars and Earth analog sites. Journal of Geophysical Research 102(E2), 4117–4129. https://doi.org/10.1029/96JE03319
4. Golombek, M. P. et al. (2021): Rock size-frequency distributions at the InSight landing site, Mars. Earth and Space Science 8. https://doi.org/10.1029/2021EA001959
5. Daubar, I. J. et al. (2014): The morphology of small fresh craters on Mars and the Moon. Journal of Geophysical Research: Planets 119.
6. Lapotre, M. G. A. et al. (2018): Morphologic diversity of Martian ripples. Geophysical Research Letters 45.
7. Warner, N. H. et al. (2020): An impact origin for hollows and craters at the InSight landing site. Journal of Geophysical Research: Planets 125, e2019JE006333.
8. Lapotre, M. G. A. et al. (2016): Large wind ripples on Mars: A record of atmospheric evolution. Science 353(6294), 55–58, mit Anhang. https://doi.org/10.1126/science.aaf3206
9. Sullivan, R. et al. (2011): Cohesions, friction angles, and other physical properties of Martian regolith from Mars Exploration Rover wheel trenches and wheel scuffs. Journal of Geophysical Research 116, E02006. https://doi.org/10.1029/2010JE003625
10. NASA: Perseverance rover components. https://science.nasa.gov/mission/mars-2020-perseverance/rover-components/
11. NASA/JPL-Caltech (2023): Perseverance AutoNav avoids a boulder, PIA26073. https://www.jpl.nasa.gov/images/pia26073-perseverance-autonav-avoids-a-boulder
