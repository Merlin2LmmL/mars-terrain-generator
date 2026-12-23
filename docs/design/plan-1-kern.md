# Plan 1: Kern, Export, Befehlszeile

Ziel: `mars-terrain generate` erzeugt ein marsähnliches Gelände mit Wahrheitskarte, das in Gazebo lädt. Grundlage: [entwurf.md](entwurf.md). Oberfläche, Satellit, Perseverance und Prüfbericht bekommen eigene Pläne.

**Festlegungen**
- Python 3.12, numpy, scipy, pillow, rasterio (nur für Marsdaten). Paket `marsterrain`, Befehl `mars-terrain`.
- Gerechnet wird in Mars-Metern, erst `terrain.py` verkleinert auf den Maßstab (Standard 1:5).
- Gleicher Seed, gleiche Einstellungen, gleiche Version: bitgleiches Ergebnis.
- Jede Zahl mit Quelle steht in `sources.py`, sonst ist sie als Annahme markiert.

| Schritt | Dateien | Schnittstelle | Nachweis |
|---|---|---|---|
| 1 Kennwerte | `hirise.py`, `stats.py`, `scripts/build_reference.py`, `data/reference_*.json` | `structure_function(z, res, lags)`, `radial_psd(z, res)` | bekannter Hurst-Exponent wird zurückgewonnen |
| 2 Einstellungen | `params.py`, `sources.py` | `Settings`, `FIELDS`, `PRESETS` | falsche Werte werden abgelehnt, jede Quelle existiert |
| 3 Große Form | `relief.py` | `synth_field(psd, n, res, rng)` | Spektrum trifft die Vorgabe |
| 4 Formen | `landforms.py` | `bedrock()`, `craters()`, `ripples()` | Tiefe/Durchmesser, Stufenhöhe, Wellenlänge |
| 5 Steine | `rocks.py` | `sample_diameters(k, area, dmin, dmax, rng)`, `Rock` | Flächenanteil folgt der Formel, Netz und Höhenfeld gleich |
| 6 Gefahren | `hazards.py` | `assess(terrain)`, `plan_task()` | Rampe und Stufe werden richtig eingestuft, sicherer Weg meidet Gefahren |
| 7 Ablauf | `terrain.py` | `generate(settings) -> Terrain` | wiederholbar, Pflichtformen vorhanden |
| 8 Export | `export.py`, `cli.py` | `export(terrain, folder)` | Gazebo lädt die Welt, LiDAR sieht das Gelände |

**Eingaben, die leicht schiefgehen:** sehr kleine Gelände (3 m), k = 0, Maßstab 1:1, Gelände ohne sicheren Weg, Ausgabeordner existiert schon. Jede bekommt einen Test.
