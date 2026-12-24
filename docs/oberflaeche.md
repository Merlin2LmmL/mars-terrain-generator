# Eigenschaften der Oberfläche

Stand: Version 0.6.0. Alle Eigenschaften des Geländes, die ein Rover oder ein LiDAR bemerkt: Wert, Beleg, Begründung der Wahl und Übereinstimmung mit dem Mars.

Herkunft der Angaben:

- **gemessen**: aus Höhenmodellen des Mars
- **Literatur**: aus einer Veröffentlichung, Nummer im Quellenverzeichnis
- **Annahme**: plausibel gewählt, nicht belegt

Naturgrößen stehen in Metern auf dem Mars, Größen des Rovers und der Simulation in Metern im Modell. Im Standardmaßstab 1:5 sind 10 cm auf dem Mars 2 cm im Modell. Bereiche aller Optionen stehen in [parameters.md](parameters.md), das Rechenverfahren in [method.md](method.md).

## 1. Voreinstellungen und Begründung

| Eigenschaft (Option) | Wert | Beleg | Begründung |
|---|---|---|---|
| Relief ab 4 m (`relief`) | 1 | gemessen, 720 HiRISE-Fenster [1] | Höhenunterschiede wie in Jezero und Gale |
| Flächenanteil der Steine (`rocks`) | 7 % | Viking 1: 7 % [4], InSight 3 bis 5 % [4], Zhurong 5 % [12], Gale 5,8 ± 1,4 % aus Satellitenbildern [11] | oberer Rand der üblichen Landestellen, aber keine Blockfelder wie bei Pathfinder (19 %) |
| Größenverteilung der Steine | F(D) = k · exp(−(1,79 + 0,152 / k) · D) | [3], bestätigt in [4, 11] | Standardmodell zur Beurteilung von Landestellen |
| Sichtbare Höhe der Steine | im Mittel 0,50 D | übliche Annahme D / 2 [4], vier Landegebiete 0,29 bis 0,54 [11] | siehe 3.2 |
| Vergrabung (`burial`) | 20 % ± 20 % | Viking 1, Viking 2, Pathfinder [13] | ergibt dieselben Anteile aufliegender, teilweise und tief vergrabener Steine |
| Kantige Steine (`angular`) | 55 % | 53 % an denselben Landestellen [13] | |
| Sandflächen (`sand`) | 15 % | 15,6 % der Bildfläche auf dem Weg von Curiosity [14] | einzige gefundene Auszählung über eine lange Fahrstrecke |
| Freier Fels (`bedrock`) | 50 % der sandfreien Fläche | 46,1 % der Bildfläche [14] | mit den Fugen bleiben 37 bis 41 % der Gesamtfläche |
| Weicher Sand (`soft`) | aller Sand | Curiosity: Schlupf bis 77 % auf Megarippeln, danach gemieden [15] | Sandfelder gelten als Gefahr |
| Abstand der Rippel (`ripple_length`) | 2,6 m | große Rippel 1 bis 5 m [8], zwischen 0,2 und 0,8 m keine [6] | mittlerer Wert |
| Höhe der Rippel (`ripple_height`) | 0,065, also 17 cm | Höhe zu Breite 0,07, Abstand zu Höhe 15 [16], Megarippel am Rand von Jezero etwa 0,2 m [17] | |
| Leeseite der Rippel | 30° | Rutschhänge auf dem Mars 30 bis 34° [18] | untere Grenze, weil das Raster Kanten rundet |
| Windrichtung (`wind`) | nach Ostsüdost | Megarippel am Rand von Jezero [17] | für andere Orte frei wählen |
| Häufigkeit der Krater (`craters`) | 7 pro Hektar über 5 m | InSight: 945 deutliche Krater ab 20 m auf 20 km² [19] | mit N ∝ D⁻² [7] auf 5 m umgerechnet: 7,6 |
| Abnutzung der Krater (`crater_wear`) | 0,75 | Tiefe zu Durchmesser 0,0085 bis 0,093 [7], frischester in Jezero 0,067 [20] | Generator: 0,016 bis 0,098 |
| Plattengröße (`slab_size`) | 1,3 m | Risse in Jezero bis etwa 10 m [21], Meridiani bis etwa 2 m, darin 10 cm [22] | zwischen beiden, vom Rover als Hindernis spürbar |
| Stufenhöhe (`ledge`) | 1,0 m | Schichten in Holden im Mittel etwa 1 m [23], Stimson-Sandstein in Gale etwa 1 m [24] | |
| Reibung fester Boden (`friction`) | 0,6, also 31° | Reibungswinkel des Regoliths 30 bis 37° [9], Testrover auf bindigem Boden bis 28° [25] | nahe am unteren Ende, da Räder Schlupf brauchen |
| Reibung weicher Sand (`friction_soft`) | 0,31, also 17° | Testrover gräbt sich in losem Sand bei 17° ein [25] | tan 17° = 0,31 |
| Größte Neigung (`slope_limit`) | 20° | Perseverance: über 94 % Schlupf bei etwa 20° [26], glatter Fels bis 22° befahren [25] | |
| Höchste Stufe (`step_limit`) | 7 cm, auf dem Mars 35 cm | AutoNav von Perseverance [10] | besser am eigenen Rover messen |
| Schüttwinkel | steiler als 35° nur Fels | Schüttwinkel von Dünensand 30 bis 35° [18] | loses Material würde abrutschen |
| Häufung (`clustering`), Gefahren (`hazards`), Sandfahnen | | Annahme | Richtung belegt, Stärke nicht |

Die Werte sind Voreinstellungen. Für eine Versuchsreihe werden einzelne davon verändert, der Rest bleibt gleich. Mögliche Spannen mit Beleg: `rocks` 0,02 (Phoenix) bis 0,19 (Pathfinder), `friction` 0,53 bis 0,75, `burial` 0,1 bis 0,35, `sand` 0 bis 0,75 (Dünenfeld).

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

| Landestelle | k |
|---|---|
| Phoenix | 2 % [4] |
| InSight | 3 % [4] |
| Spirit, Landestelle | 5 % [4] |
| Zhurong | 5 % [12] |
| Viking 1 | 7 % [4] |
| Viking 2 | 16 % [4] |
| Pathfinder | 19 % [4] |

- Erzeugt werden Steine von 0,1 bis 3 m (`rock_min`, `rock_max`). Bei k = 7 % decken sie nach der Formel 4,7 % der Fläche, gemessen im Gelände 4,1 bis 4,3 %.
- Steine unter 10 cm sind kleiner als das Raster und erscheinen nur als Farbflecken. Der Boden dazwischen ist deshalb etwas glatter als auf dem Mars.
- An den Landestellen wurden weniger große Steine gezählt, als die Formel angibt. Das liegt vor allem an den kleinen untersuchten Flächen [4].

### 3.2 Steine: Form und Lage

Höhe der Steine geteilt durch ihren Durchmesser:

| Ort | Höhe / Durchmesser | Quelle |
|---|---|---|
| übliche Annahme (Halbkugel) | 0,5 | [4] |
| Eberswalde, Steine von 1,5 bis 2,25 m | 0,29 | [11] |
| Gale | 0,36 | [11] |
| Mawrth Vallis | 0,41 | [11] |
| Holden | 0,54 | [11] |
| InSight, 81 Steine von 0,12 bis 0,78 m | 0,61 | [4] |
| **Generator** | **0,50 (5 bis 95 %: 0,27 bis 0,77)** | |

Der hohe Wert bei InSight ist nicht typisch: Aus der flachen Sicht des Landers fallen hohe Steine leichter auf [4]. Deshalb wurde die übliche Annahme 0,5 als Ziel gewählt und nicht 0,61. Die Werte aus Satellitenbildern sind eher niedrig und gelten nur für große Steine.

Form und Vergrabung von 133 Steinen ab 0,1 m Höhe bei Viking 1, Viking 2 und Pathfinder ([13], eigene Auszählung der Tabelle):

| Merkmal | Landestellen | Generator |
|---|---|---|
| spitz oder flach mit Kanten | 53 % | 55 % |
| davon mit flacher Oberseite | 39 % | 40 % |
| rund | 47 % | 45 % |
| aufliegend | 37 % | 31 % (weniger als 10 % vergraben) |
| teilweise vergraben | 55 % | 62 % |
| tief vergraben | 8 % | 7 % (mehr als die Hälfte vergraben) |

Die Grenzen 10 % und 50 % sind eine eigene Zuordnung, die Quelle nennt nur die Klassen.

- Die Steine sind je 24 kantige, flache und runde Grundkörper, gedreht und um etwa 9° gekippt (Annahme).
- Alle Steine sind konvex. Löcher, Überhänge und aneinander lehnende Bruchstücke gibt es nicht.
- Steine liegen fest. Auf dem Mars drücken Räder kleine Steine in den Boden.
- Steine liegen auch auf Hängen, von denen sie abrollen würden.

### 3.3 Steine: Verteilung

Dichte auf festem Boden 1, auf Sand 0,25. Dazu kommen Zuschläge am Fuß von Stufen, am Rand von Kratern und auf Fels, außerdem Flecken von etwa 18 m Größe. Am Rand der Mulde von InSight liegen mehr und häufiger aufliegende Steine als in ihrem Inneren [19], die Stärke (`clustering`) ist eine Annahme. An echten und geschätzten Orten sammeln sich Steine unterhalb von Hängen über 18°. Hinter 60 % der Steine über 0,5 m liegt eine Sandfahne, 0,1 D hoch und 2 D lang, in Windrichtung (Annahme).

### 3.4 Krater

| Größe | Generator | Mars |
|---|---|---|
| Zahl über D | proportional zu D⁻², über 100 m zu D⁻³·² | InSight: D⁻² bis 100 m, darüber D⁻³·² [7] |
| Tiefe / Durchmesser | 0,2 frisch bis 0,011 eingeebnet, 5 bis 95 %: 0,016 bis 0,098 | frisch 0,2 [5, 7], bei InSight 0,0085 bis 0,093 [7], frischester in Jezero 0,067 [20] |
| Randhöhe / Durchmesser | 0,036 frisch bis 0,014 eingeebnet | frisch 0,036 (Mond) und 0,03 (InSight), eingeebnet 0,014 [7, 27] |
| Querschnitt | Exponent 1,75 frisch, bis 3 eingeebnet | im Mittel etwa 1,75 bei jungen Kratern [28], eingeebnet: Annahme |
| Umriss | rund mit fünf zufälligen Wellen | Annahme |

Die Häufigkeit stammt von einer alten Lavaebene (InSight). Dort wurden 2261 Krater ab 20 m auf 20 km² gezählt, davon 1316 fast eingeebnete Mulden [19]. Gerechnet wird mit den übrigen 945. In Gegenden mit starker Abtragung wie Gale sind es vermutlich weniger, dann `craters` verringern. Kleine Krater verschwinden schneller als große [29], die Zahl unter 20 m ist deshalb eine Obergrenze.

Auswurfdecken, Strahlen und Ketten von Sekundärkratern fehlen. Im Relief der HiRISE-Fenster sind echte Krater bereits enthalten, die zusätzlichen Krater erhöhen die Höhendifferenzen geringfügig. Die Prüfung in Abschnitt 10 schließt das ein.

### 3.5 Geländestufen

Hänge werden zu Treppen, wie wenn harte Schichten langsamer abgetragen werden als weiche. Schichtdicke `ledge` · (0,4 + 1,2 · `hazards`), im Standard 1,0 m, örtlich um ein Viertel schwankend. Die Dicke ist belegt [23, 24], der Anteil betroffener Hänge (im Standard etwa die Hälfte) eine Annahme. Eine Stufe steigt über mindestens vier Rasterpunkte an und ist dadurch höchstens etwa 75° steil. Nur in erzeugtem Gelände vorhanden.

### 3.6 Felsplatten

Fels tritt dort hervor, wo er über eine geglättete Decke ragt. Er ist in Platten von im Mittel 1,3 m zerlegt. Jede Platte ist eben, folgt dem Hang und ist zusätzlich um etwa 2,5° gekippt und um 3,5 cm gehoben oder gesenkt (Standardabweichungen, Annahme). Die Fugen sind 5 cm tief, wie mit Sand gefüllt. Rissige Oberflächen dieser Größe gibt es in Jezero [21] und Meridiani [22]. Die Risse dort sind weniger tief als die Platten breit sind [22], genauere Maße wurden nicht gefunden.

Der Generator zeichnet alle Platten gleich groß. In Meridiani liegen kleine Platten in großen [22].

### 3.7 Sand und Rippel

Sand füllt Mulden bis zu einem geglätteten Niveau, bis der gewünschte Anteil erreicht ist. Darauf liegen Rippel quer zum Wind:

| Größe | Generator | Mars |
|---|---|---|
| Abstand | 2,6 m | große Rippel 1 bis 5 m [8], zwischen 0,2 und 0,8 m keine [6] |
| Höhe | bis 17 cm | 0,07 der Breite [16], bei 2,6 m also 18 cm, in Jezero etwa 0,2 m [17] |
| Querschnitt | lange flache Luvseite (im Mittel 3°), kurze steile Leeseite | ebenso [6, 8] |
| Neigung der Leeseite | 18° im Mittel, höchstens 27 bis 30° | bis zum Schüttwinkel, 30 bis 34° [18] |
| kleine Rippel obenauf | fehlen, unter dem Raster | 5 bis 12 cm Abstand [8] |

An Verzweigungen und am Rand der Felder sind die Rippel niedriger, dadurch liegt die mittlere Neigung unter 30°. Die Windrichtung ist überall gleich, auch hinter Hügeln und in Kratern. Dünen gibt es nur, wo sie im Höhenmodell stehen.

### 3.8 Weicher Sand

Aller Sand gilt als weich, im Standard 16 bis 17 % der Fläche. Curiosity rutschte auf Megarippeln mit bis zu 77 % Schlupf und sank bis zu 30 % des Raddurchmessers ein, danach wurden solche Felder gemieden [15]. Mit `soft` unter 1 bleibt der flachere Sand griffig, wie verkrustete Rippel. Mit dem LiDAR ist weicher Sand nur an den Rippeln zu erkennen, nicht an seiner Festigkeit.

## 4. Physik

### 4.1 Boden und Reifen

| Größe | Wert | Mars |
|---|---|---|
| Reibungszahl fester Boden, Fels und Steine | 0,6, entspricht 31° | Reibungswinkel des Regoliths 30 bis 37° [9], also 0,58 bis 0,75 |
| Reibungszahl weicher Sand | 0,31, entspricht 17° | Eingraben bei 17° [25] |
| Einsinken | keines | Curiosity: unter 1 cm auf festem Boden [30], bis 15 cm auf Megarippeln [15] |
| Zusammenhalt (Kohäsion) | keiner | 0 bis 2 kPa [9] |

- Ein Rad auf losem Boden kann höchstens die Scherfestigkeit des Bodens übertragen: τ = c + σ · tan φ. Ohne Kohäsion ist das ein Reibungsgesetz mit μ = tan φ. Deshalb dient der gemessene Reibungswinkel als Reibungszahl.
- Der steilste Hang ohne Rutschen folgt aus tan α = μ. Er hängt weder von der Schwerkraft noch vom Maßstab ab.
- Testrover fuhren auf bindigem Boden bis 28° und auf glattem Fels bis 22° [25]. Das sind geprüfte Steigungen, keine Rutschgrenzen. Für Rad auf Fels wurde keine Reibungszahl gefunden, dort gilt 0,6 als Annahme.
- Auf festem Boden sanken die Räder von Curiosity weniger als 1 cm ein [30], der starre Boden ist dort eine gute Näherung. **Auf Sand ist er es nicht:** Ein Rover kann rutschen, aber nicht stecken bleiben.
- Beide Reibungszahlen lassen sich einstellen und gelten in Gazebo und in der Testfahrt. Die Oberfläche ändert sich dadurch nicht.
- Boden steiler als 35° zählt als Fels, gemessen über etwa 1 m. An Kanten bleiben kurze steilere Stücke: 1,5 bis 2,5 % der Regolithfläche sind zwischen zwei Nachbarpunkten steiler.

### 4.2 Schwerkraft und Maßstab

Voreingestellt ist Erdschwerkraft, weil der Modellrover auf der Erde fährt. `--mars-gravity` setzt 3,72 m/s².

Zeit und Schwerkraft werden nicht mitskaliert. Bewegungen sind vergleichbar, wenn die Froude-Zahl v² / (g · L) gleich ist. Ein Modell 1:5 unter Erdschwerkraft mit der Geschwindigkeit v entspricht deshalb auf dem Mars

v · √(5 · 3,72 / 9,81) = 1,38 · v.

0,5 m/s im Modell entsprechen 0,7 m/s auf dem Mars. Perseverance fährt höchstens 152 m/h, das sind 0,04 m/s [31]. Der Modellrover ist im Verhältnis also viel schneller, Schwingen und Springen spielen bei ihm eine größere Rolle.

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
| Reibung | 0,6 und 0,31 | wie in Gazebo |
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
| unpassierbar | Stufe über 7 cm (`step_limit`) oder Neigung über 20° (`slope_limit`) |
| riskant | Stufe über 4,2 cm, Neigung über 14° oder weicher Sand |
| sicher | alles andere |

- Eine Stufe ist der größte Höhenunterschied in einem Feld aus 3 × 3 Punkten, also auf 4 cm Länge. **Ein Hindernis, das flacher als etwa 50° ansteigt, gilt deshalb nicht als Stufe**, auch wenn es höher als 7 cm ist.
- Die Neigung wird über etwa die halbe Länge des Rovers gemittelt. Einzelne Steine gehen darin unter.
- 7 cm entsprechen auf dem Mars 35 cm: So weit darf ein Rad von Perseverance beim autonomen Fahren absacken [10]. Ein Stein mit mittlerer Form erreicht das ab 70 cm Durchmesser.
- Beide Grenzen beschreiben einen Mars-Rover. Für den eigenen Rover sollten sie gemessen werden.

## 7. Gemessene Werte im Standardgelände

20 Gelände mit den Voreinstellungen, 30 × 30 m im Modell, Seed 1 bis 10 in Jezero und in Gale. Ein Gelände (Gale, Seed 3) liegt an einem Steilhang und steht gesondert.

| Größe | 19 Gelände | Steilhang |
|---|---|---|
| Höhenunterschied im Gelände | 0,5 bis 3,7 m | 9,3 m |
| Neigung, Median | 2,8 bis 6,1° | 16° |
| Neigung, 95 % der Fläche darunter | 8,1 bis 15,6° | 27° |
| Höhendifferenz auf 40 cm, quadratisches Mittel | 2,2 bis 4,6 cm | 5,6 cm |
| Regolith | 39 bis 43 % | 42 % |
| Fels | 37 bis 41 % | 38 % |
| Sand | 16 bis 17 % | 15 % |
| Steine | 4,1 bis 4,3 % | 4,3 % |
| Steine ab 40 cm Durchmesser (Mars) | 1160 bis 1290 | 1270 |
| riskant | 17 bis 22 % | 43 % |
| unpassierbar | 0,4 bis 2,9 % | 27 % |

Zum Vergleich die Bildanteile bei Curiosity [14]: Boden 36,3 %, Fels 46,1 %, Sand 15,6 %, große Steine 2,0 %. Es sind Anteile der Bildfläche, nahe Dinge zählen darin mehr als ferne. Der Weg führte außerdem gezielt zu Fels.

- **Das Standardgelände ist leicht**, wie es Landestellen sind: Sie werden nach wenigen Hindernissen ausgesucht. Unpassierbar sind vor allem einzelne Steine, in steileren Geländen auch Hänge.
- Mit `rocks` = 0,19 (Pathfinder) sind 2,9 % statt 0,5 % unpassierbar, mit `relief` = 2 sind 33 % statt 19 % riskant (Seed 1, Jezero). Für schwere Gelände diese beiden erhöhen oder einen steilen Ort wählen.
- Sand, Fels und Steine haben in jedem Gelände fast denselben Anteil, weil die Schwellen darauf eingestellt werden. Mehrere Seeds mit gleichen Einstellungen zeigen also nur die Streuung durch die Anordnung, nicht die Vielfalt der Marsoberfläche.

## 8. Auffälligkeiten

| Beobachtung | Ursache | Auf dem Mars |
|---|---|---|
| kantige Steine mit wenigen Flächen, ähnliche Formen | 72 Grundformen, konvex (3.2) | vereinfacht |
| alle Platten etwa gleich groß | eine Plattengröße (3.6) | nein, oft verschachtelt |
| Rippel überall gleich ausgerichtet | eine Windrichtung (3.7) | nur über kleine Gebiete |
| Sandflächen mit scharfem Rand | Sand füllt bis zu einem Niveau (3.7) | oft allmählicher Übergang |
| gleiche Platten und Rippel auf Lava wie in Jezero | kleine Formen überall nach denselben Regeln (2.3) | nein |
| ferne Landschaft ohne Steine und Sand | Raster über 3,3 m lassen sie weg | nur Darstellung |
| Hügelland mit regelmäßiger Wellenlänge um ein erzeugtes Gelände | Fortsetzung der Neigung (2.1) | nein |

## 9. Folgen für die Ergebnisse

Überlegungen aus den verbleibenden Unterschieden, keine Messergebnisse.

| Unterschied | Fahren | LiDAR-SLAM und Karte |
|---|---|---|
| kein Einsinken in Sand | weniger Schlupf, kein Steckenbleiben | Startschätzung aus der Radodometrie zu gut |
| keine Steine unter 10 cm | ruhigere Fahrt | glatter Boden |
| starre Oberfläche, feste Steine | keine Spuren | Karte bleibt gültig, wo der Rover schon war |
| kein Staub, gleicher Reflexionsgrad | | mehr gültige Messungen |
| Rauschen nicht mitskaliert | | Unsicherheit im Verhältnis zu Hindernissen fünfmal so groß wie bei einem großen Rover mit demselben Sensor |

Die meisten Unterschiede machen die Aufgabe leichter als auf dem Mars. Ein Verfahren, das im Generator scheitert, scheitert dort vermutlich auch. Der umgekehrte Schluss gilt nicht. Vergleiche zwischen Verfahren auf denselben Geländen sind davon weniger betroffen als absolute Erfolgsquoten.

Prüfen lässt sich der Einfluss mit je einer Vergleichsreihe:

- `friction` 0,53 und 0,75 statt 0,6
- `rocks` 0,03 und 0,19 statt 0,07
- `relief` 2 statt 1
- `step_limit` und `slope_limit` am echten Rover gemessen

## 10. Vorgehen

1. Höhenmodelle ausgewählt, 720 Fenster ausgeschnitten, 240 davon aus sechs eigenen Modellen zurückgelegt.
2. Aus den übrigen 480 Fenstern Leistungsspektren, Neigungen und ihren Zusammenhang bestimmt.
3. Relief aus den Spektren erzeugt oder aus dem Höhenmodell übernommen.
4. Kleine Formen in fester Reihenfolge aufgesetzt: Stufen, Krater, Fels, Sand, Steine. An echten Orten wird die Form über 4 m danach wieder auf die Messung zurückgeführt.
5. Schwellen so eingestellt, dass die gewünschten Anteile von Sand, Fels und Steinen erreicht werden.
6. Befahrbarkeit aus den fertigen Höhen berechnet.
7. 60 Gelände je Region mit echten Fenstern verglichen, auch mit den zurückgelegten: Höhendifferenzen über 4 bis 64 m, Gesamtrelief und Schiefe.
8. Kleine Formen mit veröffentlichten Messungen verglichen und in Version 0.6.0 angepasst.

| Region | im 95-%-Bereich der echten Fenster | Tabelle |
|---|---|---|
| Jezero | 92 bis 98 % | [validation_jezero.md](validation_jezero.md) |
| Gale | 93 bis 97 % | [validation_gale.md](validation_gale.md) |

Bei perfekter Übereinstimmung wären es 95 %.

Änderungen von Version 0.5.0 zu 0.6.0:

| Größe | 0.5.0 | 0.6.0 | Beleg |
|---|---|---|---|
| Höhe der Steine / Durchmesser | 0,41 | 0,50 | [4, 11] |
| Vergrabung | 35 ± 15 % | 20 ± 20 % | [13] |
| Kantige Steine | 70 % | 55 % | [13] |
| Kleinster Stein | 0,2 m | 0,1 m | Raster |
| Leeseite der Rippel | höchstens 13° | bis 30° | [18] |
| Krater über 5 m je Hektar | 1 | 7 | [7, 19] |
| Randhöhe eines mittleren Kraters / Durchmesser | 0,004 | 0,021 | [7] |
| Sand, freier Fels | 35 %, 30 % | 15 %, 50 % | [14] |
| Stufenhöhe | 1,5 m | 1,0 m | [23, 24] |
| Reibung fest, weich | 0,9 und 0,35 | 0,6 und 0,31 | [9, 25] |
| Stufen und Plattenkanten | sprunghaft, gezackt | über mehrere Rasterpunkte | Raster |
| Loser Boden über 35° | möglich | wird Fels | [18] |

Jedes Gelände lässt sich wiederholen: Gleiche Version, gleicher Seed und gleiche Einstellungen ergeben dieselbe Oberfläche. `report.json` enthält alle Einstellungen, die Annahmen und die Quellen.

## Quellen

V: Zahl im Volltext nachgelesen. Z: nur die Zusammenfassung gelesen. A: nur ein Auszug gelesen. Bei Z und A vor dem Zitieren den Volltext prüfen.

1. NASA / USGS: Released HiRISE Digital Terrain Models. https://doi.org/10.5066/P9VQTS7V (Datensatz)
2. Fergason, R. L., Hare, T. M. & Laura, J. (2018): HRSC and MOLA Blended Digital Elevation Model at 200m v2. Astrogeology PDS Annex, U.S. Geological Survey. (Datensatz)
3. Golombek, M. & Rapp, D. (1997): Size-frequency distributions of rocks on Mars and Earth analog sites. Journal of Geophysical Research 102(E2), 4117–4129. https://doi.org/10.1029/96JE03319 (Z, Formel aus [4] und [11])
4. Golombek, M. P. et al. (2021): Rock size-frequency distributions at the InSight landing site, Mars. Earth and Space Science 8. https://doi.org/10.1029/2021EA001959 (V)
5. Daubar, I. J. et al. (2014): The morphology of small fresh craters on Mars and the Moon. Journal of Geophysical Research: Planets 119. (Z)
6. Lapotre, M. G. A. et al. (2018): Morphologic diversity of Martian ripples. Geophysical Research Letters 45(19). https://doi.org/10.1029/2018GL079029 (V)
7. Warner, N. H. et al. (2020): An impact crater origin for the InSight landing site at Homestead hollow, Mars. Journal of Geophysical Research: Planets 125, e2019JE006333. https://doi.org/10.1029/2019JE006333 (V)
8. Lapotre, M. G. A. et al. (2016): Large wind ripples on Mars: A record of atmospheric evolution. Science 353(6294), 55–58, mit Anhang. https://doi.org/10.1126/science.aaf3206 (V)
9. Sullivan, R. et al. (2011): Cohesions, friction angles, and other physical properties of Martian regolith from Mars Exploration Rover wheel trenches and wheel scuffs. Journal of Geophysical Research 116, E02006. https://doi.org/10.1029/2010JE003625 (Z, dazu Tagungsbeitrag derselben Autoren: LPSC 2010, Nr. 1879, V)
10. NASA/JPL-Caltech (2023): Perseverance AutoNav avoids a boulder, PIA26073. https://www.jpl.nasa.gov/images/pia26073-perseverance-autonav-avoids-a-boulder (V)
11. Golombek, M. et al. (2012): Detection and characterization of rocks and rock size-frequency distributions at the final four Mars Science Laboratory landing sites. The Mars Journal 7, 1–22. (V, Tabelle 2)
12. Chen, Z. et al. (2022): Rock abundance and erosion rate at the Zhurong landing site in southern Utopia Planitia on Mars. Earth and Space Science 9, e2022EA002252. https://doi.org/10.1029/2022EA002252 (V)
13. Golombek, M. P. et al. (2003): Probability of impacting and accessing rocks at the MER landing sites. Vortrag, Folien 18 bis 21. https://marsoweb.nas.nasa.gov/landingsites/mer2003/doc/arcadia_03/talks/Golombek/Golombek_Rock_Prob_4th.pdf (V). Veröffentlicht dazu: Golombek et al. (2003), Journal of Geophysical Research 108(E12), 8086. https://doi.org/10.1029/2002JE002035 (Z)
14. Swan, R. M. et al. (2021): AI4MARS: A dataset for terrain-aware autonomous driving on Mars. CVPR Workshops, 1982–1991. https://doi.org/10.1109/CVPRW53098.2021.00226 (V, Abbildung 3)
15. Arvidson, R. E. et al. (2017): Mars Science Laboratory Curiosity rover megaripple crossings up to sol 710 in Gale crater. Journal of Field Robotics 34(3), 495–518. https://doi.org/10.1002/rob.21647 (Z)
16. Kozakiewicz, J. et al. (2024): Coarse-grained ripples investigated by the Opportunity rover on Meridiani Planum, Mars. Journal of Geophysical Research: Planets 129(3), e2023JE008225. https://doi.org/10.1029/2023JE008225 (A)
17. Martin, N. D. et al. (2026): Overview and SuperCam results of the Kerrlaguna megaripples on the rim of Jezero crater, Mars. 57th Lunar and Planetary Science Conference, Nr. 1307. https://www.hou.usra.edu/meetings/lpsc2026/pdf/1307.pdf (V)
18. Atwood-Stone, C. & McEwen, A. S. (2013): Avalanche slope angles in low-gravity environments from active Martian sand dunes. Geophysical Research Letters 40(12), 2929–2934. https://doi.org/10.1002/grl.50586 (Z)
19. Golombek, M. et al. (2020): Geology of the InSight landing site on Mars. Nature Communications 11, 1014. https://doi.org/10.1038/s41467-020-14679-1 (V)
20. Schuyler, A. et al. (2020): Crater morphometry on the dark-toned mafic floor unit at Jezero crater, Mars. 51st Lunar and Planetary Science Conference, Nr. 1608. https://www.hou.usra.edu/meetings/lpsc2020/pdf/1608.pdf (V)
21. Jhoti, E. et al. (2024): Formation of polygonal fractures on Earth and Mars: Subsurface insights from ground-penetrating radar. 55th Lunar and Planetary Science Conference, Nr. 2308. https://www.hou.usra.edu/meetings/lpsc2024/pdf/2308.pdf (V)
22. Chan, M. A. et al. (2007): Polygonal cracking and "Wopmay" weathering patterns on Earth and Mars. 38th Lunar and Planetary Science Conference, Nr. 1398. https://www.lpi.usra.edu/meetings/lpsc2007/pdf/1398.pdf (V)
23. Stack, K. M., Grotzinger, J. P. & Milliken, R. E. (2010): Statistical analysis of bed thickness distributions in layered deposits on Mars. First International Conference on Mars Sedimentology and Stratigraphy, Nr. 6013. https://www.lpi.usra.edu/meetings/marssed2010/pdf/6013.pdf (V)
24. Banham, S. G. et al. (2018): Ancient Martian aeolian processes and palaeomorphology reconstructed from the Stimson formation. Sedimentology 65(4), 993–1042. https://doi.org/10.1111/sed.12469 (Z)
25. Heverly, M. et al. (2013): Traverse performance characterization for the Mars Science Laboratory rover. Journal of Field Robotics 30(6), 835–846. https://doi.org/10.1002/rob.21481 (Z)
26. Maimone, M. et al. (2026): Roving on the edge: Robotic operations power Perseverance's ascent of Jezero crater rim. https://www-robotics.jpl.nasa.gov/media/documents/2026_RO_AAS_final.pdf (V)
27. Pike, R. J. (1977): Size-dependence in the shape of fresh impact craters on the moon. In: Impact and Explosion Cratering. (nach [7])
28. Watters, W. A. et al. (2015): Morphometry of small recent impact craters on Mars. Journal of Geophysical Research: Planets 120(2), 226–254. https://doi.org/10.1002/2014JE004630 (Z)
29. Sweeney, J. et al. (2018): Degradation of 100-m-scale rocky ejecta craters at the InSight landing site on Mars. Journal of Geophysical Research: Planets 123(10), 2732–2759. https://doi.org/10.1029/2018JE005618 (Z)
30. Arvidson, R. E. et al. (2014): Terrain physical properties derived from orbital data and the first 360 sols of Mars Science Laboratory Curiosity rover observations in Gale crater. Journal of Geophysical Research: Planets 119(6), 1322–1344. https://doi.org/10.1002/2013JE004605 (Z)
31. NASA: Perseverance rover components. https://science.nasa.gov/mission/mars-2020-perseverance/rover-components/ (V)
