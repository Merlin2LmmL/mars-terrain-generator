# Mars-Terrain-Generator: Entwurf

Stand: 23.12.2026. Status: freigegeben am 23.12.2026.

## 1. Wozu

Für die W-Seminararbeit „Unsicherheitsgesteuerte Navigation eines Mars-Rovers mittels LiDAR-SLAM“ fährt der Rover in der Simulation von einem Start zu einem bekannten Ziel durch unbekanntes Gelände. Gemessen wird, ob er sichere und unsichere Stellen richtig einschätzt und ob eine unsicherheitsgesteuerte Fahrweise die Abweichung zwischen geschätzter und tatsächlicher Trajektorie verringert.

Dafür braucht es Gelände, das

- dem Mars nachweisbar ähnelt und in der Arbeit mit Quellen begründet werden kann,
- in beliebiger Zahl neu erzeugt werden kann (tausende Läufe, jedes Mal anderes Gelände),
- unpassierbare Stellen enthält und eine Wahrheitskarte mitliefert.

Zweites Ziel: ein öffentliches GitHub-Projekt, das andere für eigene Arbeiten nutzen und zitieren können.

### Ziele
1. Drei Quellen: **Generiert**, **Satellit + Verfeinerung**, **Perseverance**.
2. Bei Satellit und Perseverance den Ort auf einer Karte wählen oder zufällig ziehen.
3. Generiertes Gelände ist statistisch an echte Messdaten angepasst, und das wird geprüft.
4. Viele Einstellungen, aber eine ruhige Oberfläche.
5. Export für Gazebo und andere Simulatoren, auch ohne Oberfläche in großer Zahl.
6. Jedes Gelände ist durch Seed und Einstellungen exakt wiederholbar und trägt ein Herkunftsprotokoll.

### Nicht Teil dieses Projekts
Die Massensimulation in Gazebo, die SLAM-Verfahren und die Fahrstrategie des Rovers. Das sind eigene Folgeprojekte. Verformbarer Boden (Einsinken) wird nicht simuliert, Sand wirkt nur über Reibung.

### Woran es scheitern würde
- Es sieht wieder aus wie Knete mit aufgesetzten Steinen und gleichen Ringkratern.
- Die Arbeit behauptet Messdaten, wo modelliert wurde.
- Die Oberfläche erschlägt mit Reglern.

## 2. Grundlage: die Studie

**Ruesch et al. (2021)**, *Synthetic topography from the decameter to the centimeter scale on Mars for scientific and rover operations of the ESA-Roscosmos ExoMars mission*, Planetary and Space Science 205, 105301, https://doi.org/10.1016/j.pss.2021.105301.

Übernommen wird der Grundgedanke: ein Höhenmodell aus Orbitdaten (dort 0,25 m) wird mit modellierten Kleinformen, vor allem Steinen, zu einer Topografie im Zentimeterbereich ergänzt. Die Menge der Kleinformen wird aus dem abgeleitet, was in den HiRISE-Daten messbar ist.

**Vorarbeit, frei lesbar (CC BY 4.0):** Ruesch, Vago & Sefton-Nash (2019), EPSC-DPS2019-1548-1. Dort wird aus Schattenlängen in HiRISE-Bildern der Flächenanteil k* von Blöcken und Kanten bestimmt und nach Golombek & Rapp (1997) und Golombek et al. (2003) auf kleinere Steine übertragen. Die Autoren nennen selbst die Annahme, dass das an den Viking-Landeplätzen gewonnene Modell übertragbar ist.

**Was wir anders machen**

| | Ruesch et al. | Dieses Projekt |
|---|---|---|
| Gebiet | Oxia Planum | wählbar, Standard Jezero, auch Gale |
| Orbitdaten | 0,25 m, aus Stereo und Schattierung | 1 m, fertige HiRISE-Modelle |
| Auflösung am Ende | 1 cm auf dem Mars | 10 cm auf dem Mars = 2 cm im Modell |
| Maßstab | 1:1 | 1:5 |
| Kleinformen | aus HiRISE-Schatten je Gebiet | k einstellbar, Standard aus Literatur, Prüfung mit Perseverance |
| Rein generiertes Gelände | nein | ja |

**k und k\* sind nicht dasselbe:** k zählt nur Steine, k\* bei Ruesch Steine und Felskanten zusammen. Der Generator führt deshalb k\* als Gesamtwert und zieht die Fläche der selbst erzeugten Felskanten davon ab, bevor Steine gestreut werden. Der Standard 0,07 stammt aus der Zusammenfassung (Oxia Planum) und gilt bis zum Lesen des Volltexts als Annahme.

**Offen:** Der Volltext von 2021 ist nicht frei zugänglich, bekannt ist bisher die Zusammenfassung (u. a. Reliefanteil in Oxia Planum 0–30 %, Mittel 7 ± 5 %). Vor dem Zitieren von Einzelheiten muss er beschafft werden (Hochschulbibliothek, Fernleihe, Anfrage beim Autor an der Uni Münster oder ab Januar das Basler Repositorium, https://edoc.unibas.ch/87739/). Die Arbeit von 2019 ist als Konferenz-Abstract zu kennzeichnen. Erst dann wird die Tabelle oben endgültig.

## 3. Daten, geprüft am 23.12.2026

**HiRISE-Höhenmodelle (USGS)**
- 1262 Modelle im Katalog, davon 951 mit 1-m-Raster. Um Jezero 6, um Gale 12 mit 1-m-Raster.
- Lizenz CC0. Zitat: DOI 10.5066/P9VQTS7V.
- Eigene Messung an 6 Modellen (Jezero, Gale, Oxia): Unter etwa 4 m sind die Daten geglättet. Der lokale Hurst-Exponent geht dort gegen 1 und fällt darüber meist auf 0,6–0,9. Das passt zu Kirk et al. (2021), die für Stereo-Höhenmodelle 10–20 Bildpixel tatsächliche Auflösung fanden.
- Folge für die Quelle Satellit: **Formen über 4 m (Modell: 80 cm) gelten als gemessen, alles darunter als modelliert.** Bei Perseverance gilt die Grenze je Stelle nach Punktabstand, mindestens aber die Rasterweite (10 cm auf dem Mars).

**Perseverance-Geländemodelle (NASA PDS, Bündel `mars2020_navcam_ops_mesh`)**
- OBJ mit Textur, 315 Marstage zwischen Sol 2 und 658 im Verzeichnis, 16–57 MB je Datei.
- Eigene Messung an einer Datei (Sol 200): Punktabstand 1,5 cm bis 3 m Entfernung, 3 cm bis 6 m, 5 cm bis 10 m, 25 cm ab 15 m, 1,2 m ab 50 m.
- Eine Datei ist nur ein schmaler Ausschnitt aus einer Blickrichtung, mit Löchern hinter Steinen. Mit der Entfernung nimmt das Messrauschen sichtbar zu.
- Folge: Alle Bilder eines Standorts werden zusammengesetzt. Brauchbar ist etwa ein Kreis von 15 m Radius, im Modell also ein Feld von rund 6 × 6 m.
- Standort: Der Dateiname enthält Site und Drive (z. B. `N0071172` = Site 7, Drive 1172). Die Koordinaten dazu stehen im PDS-Bündel `mars2020_rover_places` (`best_interp.csv`).

## 4. Maßstab

**1:5**, Länge, Breite und Höhe gleich, Neigungen bleiben also echt. Begründung: Perseverance hat 52,5-cm-Räder, der Rover (LümmelBot) 11,2 cm, das ergibt 1:4,7. Die Länge ergibt 1:7,5 (3 m zu 40 cm). Entscheidend für das Überfahren ist das Rad. Probe: NASAs Grenze für Radabsturz (35 cm) wird zu 7 cm, die Annahme für den LümmelBot ist 6 cm.

Einstellbar von 1:1 bis 1:10. **Alle Gesetze (Steine, Krater, Rippel) werden in Mars-Metern gerechnet und erst am Ende verkleinert.**

## 5. Bauwege

1. **Ein Ablauf, mehrere Quellen (gewählt).** Die Quelle liefert die große Form, danach durchlaufen alle dieselben Schritte. Eine Methode zu erklären, Gelände untereinander vergleichbar.
2. Generator und Import getrennt. Schneller begonnen, aber zwei Methoden und schlecht vergleichbar. Verworfen.
3. Nur Perseverance-Modelle. Am echtesten, aber kleine Flächen, Löcher und eine begrenzte Zahl von Orten. Verworfen als alleiniger Weg, aber als dritte Quelle und als Maßstab übernommen.

```
Generiert ─────────┐
Satellit (HiRISE) ─┼→ Verfeinerung → Verkleinern 1:5 → Wahrheitskarte → Prüfung → Export
Perseverance ──────┘   (nur wo keine Messung vorliegt)
```

## 6. Die drei Quellen

### 6.1 Generiert
- **Vorbild:** Standard ist Jezero, weil von dort auch die verwendeten Bodendaten (Perseverance) stammen. Gale ist als zweites Vorbild wählbar. „Marsähnlich“ heißt in der Arbeit also genauer „Jezero-ähnlich“.
- **Große Form:** Zufallsfeld, dessen Rauheit je Größenstufe aus echten 1-m-Ausschnitten stammt. Jedes Gelände zieht seine Zielwerte aus der Streuung der echten Ausschnitte, damit tausend Gelände so verschieden sind wie tausend Orte in der Vorbildregion.
- **Geologische Formen darauf:** Felsstufen und Schichtkanten, Kraterwände, Sandfelder in Senken, Schutthügel.
- **Landschaftstypen als Vorlagen:** Ebene, Felsplatten, Dünenfeld, Kraterrand, Blockfeld, Gemischt.

### 6.2 Satellit + Verfeinerung
- Karte mit allen HiRISE-Modellen. Der Ausschnitt entspricht der eingestellten Geländegröße mal Maßstab (30 × 30 m im Modell = 150 × 150 m auf dem Mars).
- Orte anklicken oder „Zufälliger Ort“ (optional nur in Jezero, Gale oder einem gewählten Bereich, wahlweise nur Orte mit Steilstellen und sicherem Weg).
- Gemessene Formen über 4 m bleiben unverändert. Ergänzt werden nur Formen darunter.
- **Es werden keine Klippen oder Krater über 4 m erfunden.**
- Orte mit Datenlücken oder erkennbaren Fehlern (Kästen, Nahtlinien, glatte Facetten) werden abgelehnt oder markiert.
- **Große Steine aus dem Foto:** Zum Höhenmodell gibt es ein HiRISE-Foto mit 25 cm je Pixel. Steine ab etwa 1–1,5 m werden über ihren Schatten gefunden und an der echten Stelle gesetzt, Herkunft „gemessen“. Kleinere folgen weiter der Verteilung.

**Regeln für das Kleine:** Aus den Perseverance-Daten wird bestimmt, wie Steinanteil, Kantenhöhe und Rippel mit dem zusammenhängen, was der Satellit am selben Ort sieht (Neigung, Rauheit, Helligkeit). Mit diesen Regeln wird jeder andere Ort aufgefüllt.
- Zuerst einfache, erklärbare Zusammenhänge, kein neuronales Netz: Es gibt nur rund 315 Messtage, viele davon fast am selben Ort.
- Prüfung: An zurückgehaltenen Haltepunkten von Perseverance wird das Gelände nur aus Satellitendaten erzeugt und mit den Bodendaten verglichen.
- Das Ergebnis ist statistisch richtig, nicht Stein für Stein. Die Regeln stammen aus Jezero, ihre Übertragung auf andere Orte ist eine Annahme und steht so im Protokoll.

**Orte ohne HiRISE-Höhenmodell:** Drei Stufen, die Stufe steht gut sichtbar beim Gelände.

| Stufe | Daten | Was echt ist |
|---|---|---|
| gemessen | HiRISE-Höhenmodell, 1–2 m | Formen ab etwa 4 m |
| teils gemessen | CTX-Höhenmodell (etwa 20 m, nur Teile, noch zu prüfen), CTX-Mosaik (5 m, 99,5 % des Mars) | Hänge und größere Formen |
| typisch für die Gegend | MOLA/HRSC (200 m, ganzer Mars), Wärmebilder von THEMIS (noch zu prüfen) | nur Neigung und Untergrund |

Ein Gelände von 150 × 150 m ist kleiner als ein Punkt der weltweiten Höhenkarte. Die weltweiten Daten können deshalb nur die Regeln steuern (Neigung, Fels oder Sand), nicht die Form liefern.

**Erweiterung nach Version 1.0: Höhen aus Fotos**
- Wo es nur ein Foto gibt, schätzt ein neuronales Netz die Höhe aus dem Bild. Trainiert wird mit Paaren aus HiRISE-Foto und Höhenmodell, geprüft an Modellen, die das Netz nie gesehen hat. Vorbild: MADNet (Tao et al. 2021), vor Verwendung nachlesen.
- Eigene Herkunft „geschätzt“, nie „gemessen“. Der gemessene Fehler steht im Protokoll.
- Grenze: Ein Foto zeigt Helligkeit, nicht Höhe. Dunkler Sand und Schatten sind nicht immer zu unterscheiden, unter 25 cm ist nichts zu sehen.
- Steine und Kleinformen kommen weiter aus Formeln mit Quelle. Die Messfahrten hängen nicht von dieser Erweiterung ab.

### 6.3 Perseverance
- Karte mit der Fahrstrecke. Standort anklicken oder zufällig ziehen.
- Alle Navcam-Modelle des Standorts werden zusammengesetzt, in Entfernung und Qualität gewichtet, Punkte weiter als 15 m verworfen.
- Kleine Löcher werden interpoliert, größere mit der Verfeinerung gefüllt und als „modelliert“ markiert. Standorte mit zu wenig Abdeckung werden nicht angeboten.
- Standardgröße 6 × 6 m im Modell. Mit „Umgebung ergänzen“ kommt außen das HiRISE-Modell desselben Orts mit Verfeinerung hinzu, sodass 30 × 30 m möglich sind.

## 7. Verfeinerung

Reihenfolge wie in der Natur: Fels, dann Krater, dann Steine, dann Sand, der alles teilweise verdeckt.

| Baustein | Regel | Quelle |
|---|---|---|
| Steine, Menge und Größe | F(D) = k·exp(−q·D), q = 1,79 + 0,152/k, D in Metern auf dem Mars. k\* einstellbar 0–0,30, Standard 0,07 (Annahme, siehe Abschnitt 2) | Golombek & Rapp 1997, Golombek et al. 2003, 2021; Standardwert aus Ruesch et al. 2021 |
| Steine, Form | mehrere Formfamilien (kantig, plattig, gerundet), zufällig gedreht, teilweise eingegraben, mit Sandschwanz | Verhältnis Höhe zu Durchmesser: Quelle noch zu suchen |
| Steine, Lage | gehäuft an Kraterrändern, Hangfüßen und Felsstufen, nicht gleichmäßig | InSight: Steine liegen gehäuft um Auswurfkrater (Golombek et al. 2021) |
| Kleine Krater | Tiefe/Durchmesser von 0,23 (frisch) bis etwa 0,01 (stark verwittert), die meisten verwittert, Rand abgetragen, mit Sand gefüllt | Daubar et al. 2014; Sweeney et al. 2018; Homestead Hollow, 27 m breit und 0,3 m tief (Warner et al. 2020) |
| Rippel und Dünen | Wellenlängen im Meterbereich und darüber, zwischen 20 und 80 cm keine; scharfer Kamm, eine Hauptwindrichtung | Lapotre et al. 2018; Silvestro et al. 2020 |
| Felsplatten, Stufen | flache Platten mit Rissen und Kanten, wo Sand fehlt | Vorbild Perseverance-Bilder, Kennwerte aus den Geländemodellen |
| Feinrelief | setzt die gemessene Rauheit unter 4 m fort | eigene Messung an Perseverance-Modellen bis 6 m Entfernung |

Jede Zahl steht im Programm mit ihrer Quelle an einer Stelle (`sources`), daraus entsteht das Quellenverzeichnis im Protokoll automatisch. Was keine Quelle hat, wird dort als Annahme geführt.

## 8. Gefahren und Wahrheitskarte

**Rovergrenzen** (einstellbar, Standard LümmelBot): Stufe 60 mm, Neigung 20°, Fläche 30 × 40 cm. Stufe und Neigung sind Annahmen, keine Messungen.

**Gefahrenarten**
- *Hindernis:* Steine über der Stufengrenze, steile Wände
- *Abbruchkante:* Stufe nach unten, aus der Ferne vom LiDAR nur als Lücke sichtbar
- *Weicher Sand:* geometrisch unauffällig, niedrige Reibung

**Ebenen der Wahrheitskarte** (gleiches Raster wie das Gelände): Höhe, Neigung, größte Stufe unter der Roverfläche, Material (Fels, Regolith, Sand, Stein), Gefahrenart, Befahrbarkeit (sicher, riskant, unpassierbar), Herkunft (gemessen, interpoliert, modelliert).

**Start und Ziel:** Das Programm setzt beide so, dass es mindestens einen sicheren Weg gibt und der direkte Weg blockiert oder riskant ist. Einstellbar ist, wie viel länger der sichere Weg sein darf. Generierte Gelände, die das nicht erfüllen, werden verworfen. **Die Verwerfungsquote wird protokolliert**, weil die Auswahl das Ergebnis verzerren kann.

## 9. Wie nah am Original?

Verglichen werden generierte Gelände mit echten Ausschnitten, die beim Anpassen **nicht** benutzt wurden:
- Rauheit je Größenstufe (4–64 m aus HiRISE, 20 cm–1 m aus Perseverance, feiner löst das Raster nicht auf). Zwischen 1 und 4 m gibt es keine gute Messung, dieser Bereich wird als Lücke genannt.
- Verteilung der Neigungen
- Verhältnis von Kuppen zu Senken
- Steine: Größenverteilung gegen die Formel, dazu unabhängig an drei Perseverance-Standorten gezählt (Programm markiert Steine, danach Korrektur von Hand)

**Bestanden** ist die Prüfung, wenn sich generierte und echte Ausschnitte nicht stärker unterscheiden als echte Ausschnitte untereinander (Vergleich mit dem 95-%-Bereich echt gegen echt). Geprüft wird eine Menge von Geländen mit Standardeinstellungen, einmal vor und einmal nach dem Verwerfen aus Abschnitt 8, damit die Verzerrung durch die Auswahl sichtbar wird.

**Vorlagen und verstellte Regler** sind damit nicht automatisch geprüft. Für das einzelne Gelände zeigt die Oberfläche nur, ob seine Kennwerte im Bereich echter Ausschnitte liegen. Für Messfahrten in der Arbeit gilt: nur geprüfte Einstellungen verwenden.

Dazu ein **Blindtest**: Schattierte Bilder echter und generierter Gelände in zufälliger Reihenfolge. Liegt die Trefferquote von Testpersonen nahe 50 %, ist das Aussehen überzeugend. Die Seite dafür liegt dem Projekt bei.

Das Ergebnis wird als Bericht mit Diagrammen erzeugt und kann in die Seminararbeit übernommen werden.

**Zulässige Aussage:** „marsähnliches Testgelände im Maßstab 1:5, an Messdaten angepasst und gegen unabhängige Ausschnitte geprüft“. **Nicht zulässig:** „exakte Marsoberfläche“.

## 10. Oberfläche

Lokale Webansicht, gestartet mit einem Befehl. Drei Quellen oben, wenige Hauptregler links, Rest eingeklappt.

```
┌──────────────────────────────────────────────────────────────┐
│  [ Generiert ]  [ Satellit ]  [ Perseverance ]      DE | EN  │
├───────────────┬──────────────────────────────────────────────┤
│ Vorlage     ▾ │                                              │
│ Größe    30 m │              3D-Ansicht                      │
│ Steine   ──●─ │         (bei Satellit/Perseverance           │
│ Relief   ─●── │          zuerst die Karte)                   │
│ Sand     ──●─ │                                              │
│ Gefahren ─●── │                                              │
│               │  Ansicht: Natürlich · Gefahren · Herkunft    │
│ ▸ Mehr        ├──────────────────────────────────────────────┤
│               │  Sicherer Weg 41 m · direkt 30 m · 12 %      │
│ Seed 4711  ⟳  │  unpassierbar · im Bereich echter Daten: ja  │
│ [ Erzeugen ]  │                          [ Exportieren ]     │
└───────────────┴──────────────────────────────────────────────┘
```

- **Immer sichtbar:** Vorlage, Größe, Steine, Relief, Sand, Gefahren, Seed.
- **Unter „Mehr“, in Gruppen eingeklappt:** Steine (k, kleinster/größter, Form, Vergrabung, Häufung), Krater (Anzahl, Verwitterung), Sand (Windrichtung, Wellenlänge, Höhe, weiche Stellen), Fels (Plattenanteil, Stufenhöhe), Rover (Stufe, Neigung, Breite, Länge), Maßstab und Auflösung, Aufgabe (Abstand Start–Ziel, Umwegfaktor).
- Jede Einstellung hat eine kurze Erklärung und, falls vorhanden, ihre Quelle. Verstellte Werte sind markiert und einzeln zurücksetzbar.
- Beim Verstellen sofort eine grobe Vorschau, volle Auflösung erst mit „Erzeugen“.

### Testfahrt

Ein Knopf „Testfahrt“ setzt einen Rover an den Start. Gesteuert wird mit Tastatur oder Gamepad, Kamera von oben, von hinten oder vom Rover aus.

- Mitgeliefert wird der LümmelBot (vereinfacht aus `luemmelbot_sim`), eigene Rover lassen sich als URDF mit Netzen importieren. Die Rovergrenzen aus Abschnitt 8 werden dabei aus den Maßen vorgeschlagen.
- Einfaches Fahrmodell: Der Rover liegt mit den Rädern auf dem Gelände und neigt sich mit. An Stufen über der Grenze bleibt er stehen, über der Neigungsgrenze kippt oder rutscht er, auf weichem Sand dreht er teilweise durch.
- Anzeige: Neigung, gefahrene Strecke, Gefahrenklasse unter dem Rover.
- **Zweck:** Gefahrenkarte von Hand prüfen und vorführen. Die Physik ist vereinfacht, Fahrten hier sind keine Messdaten. Messfahrten laufen in Gazebo, dort mit dem vorhandenen `luemmelbot_sim` und `teleop_twist_keyboard`.
- Der echte Rover wird hierüber nicht gesteuert.

## 11. Export und Massenerzeugung

- **Gazebo Harmonic:** fertige SDF-Welt mit Gelände, großen Steinen als eigene Körper, Reibung je Material, Marsschwerkraft optional. Einbindbar in das vorhandene `luemmelbot_sim`.
- **Allgemein:** OBJ und STL, Höhenkarte als 16-Bit-PNG und GeoTIFF, Steinliste als CSV.
- **Wahrheitskarte:** NumPy-Datei und PNG je Ebene, Start, Ziel und sicherer Weg als JSON.
- **Bau des echten Testgeländes:** Höhen als CSV in wählbarem Raster.
- **Protokoll:** JSON und lesbare Fassung mit Seed, Einstellungen, Programmversion, Datenquellen, Quellenliste, Annahmen.

Befehl ohne Oberfläche: `mars-terrain batch --count 1000 --seed 1 --preset gemischt --out ordner`, nutzt alle Prozessorkerne. Gleicher Seed und gleiche Version ergeben dasselbe Gelände. So kann jedes Gelände einmal mit und einmal ohne Fahrstrategie befahren werden (gepaarter Vergleich).

Zielwert (nicht gemessen): unter 10 s je Gelände von 30 × 30 m bei 2 cm Raster auf dem Laptop.

## 12. Technik

- Python 3.12 mit numpy und scipy für alles, was rechnet. Die GeoTIFFs liest ein eigenes kleines Modul (`cog.py`), damit echte Orte auch auf der Webseite ohne Server gehen. Die Webansicht (three.js, Leaflet) zeigt nur an.
- Neues Projekt. Aus dem alten Ordner `Terrain-Generator` werden die Kartenansicht und das Lesen der HiRISE-Ausschnitte übernommen, der Rest nicht. Der alte Ordner bleibt unverändert.
- Marsdaten werden bei Bedarf direkt von NASA/USGS geladen und lokal zwischengespeichert, nicht im Repository verteilt. Im Repository liegen nur die berechneten Kennwerte und einige kleine Beispielgelände, damit der Generator ohne Internet läuft.
- **Vorversuch in Gazebo 8.11 (23.12.2026, Laptop):** Als Dreiecksnetz sieht der LiDAR das Gelände (Fehler im Median 5 mm), Körper liegen richtig auf, 2 Mio. Dreiecke laden in 8 s und laufen ohne Rover mit 2,2-facher Echtzeit. Das fertige Gelände läuft mit LiDAR und acht rollenden Kugeln mit 3,2-facher Echtzeit, in Kacheln geteilt nur mit 1,4- bis 2,6-facher. Als Höhenkarte kam innerhalb von 90 s kein LiDAR-Scan. Exportiert wird deshalb ein Netz mit höchstens 2 Mio. Dreiecken.
- Automatische Tests: Wiederholbarkeit, Steinverteilung gegen Formel, gemessene Formen unverändert, sicherer Weg vorhanden, Export lädt in Gazebo.

## 13. GitHub

- Öffentliches Repository `mars-terrain-generator` unter `Merlin2LmmL`, Lizenz MIT.
- README auf Englisch mit Bildern (echt neben generiert), Schnellstart in drei Zeilen, Tabelle „gemessen / modelliert / angenommen“, Prüfergebnissen und Grenzen. Methodenbeschreibung auf Englisch und Deutsch, die deutsche als Vorlage für die Seminararbeit.
- `CITATION.cff`, damit GitHub „Cite this repository“ anzeigt. Für einen festen DOI kann später Zenodo verbunden werden (eigene Anmeldung nötig).
- Versionen: Für die Seminararbeit wird eine feste Version verlinkt, nicht der laufende Stand.
- Beispieldatensatz mit 20 geprüften Geländen als Release.

## 14. Reihenfolge

1. Gazebo-Vorversuch und Kennwerte aus HiRISE berechnen, dann Kern: große Form, Verfeinerung, Wahrheitskarte, Export, Befehlszeile
2. Oberfläche mit der Quelle „Generiert“
3. Perseverance mit Karte und Zusammensetzen
4. Kleinformen und Regeln aus Perseverance bestimmen
5. Satellit mit Karte und Zufallsort (**fertig**, Kleinformen noch nach den allgemeinen Formeln), Auffüllen nach den Regeln, Prüfbericht, Blindtest
6. Testfahrt im Browser (**fertig**, ohne eigenen Rover als URDF)
7. README, Methodentext, Beispieldatensatz, Version 1.0
8. Danach, wenn Zeit ist: Orte ohne Höhenmodell mit neuronalem Netz

Abgabe der Seminararbeit ist der 1. November 2027. Für die Arbeit nötig sind die Schritte 1 bis 4 und der Prüfbericht aus Schritt 5, der Rest ist Zugabe und kann bei Zeitnot warten.

Nach jedem Schritt gibt es etwas zum Ansehen. Das Aussehen wird schon nach Schritt 1 an echten Bildern gemessen, nicht erst am Ende.

## 15. Den Umsetzenden überlassen

Dateiaufbau, Webserver, genaue Rechenverfahren für Zufallsfeld und Netzvereinfachung, Farbgestaltung, Schwellen für „zu wenig Abdeckung“, solange die Regeln oben gelten.
