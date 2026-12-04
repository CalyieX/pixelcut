# Auswahl läuft nicht aus (P2): Kriterium, eingefroren 04.12.2026 vor der Messung

**Befund (Entwicklung, blinde Menge 1 = verbraucht):** `swap` lieferte bei chelsea circle 5351 und china circle 5452 kein Ergebnis („mehr als ein Viertel des Bilds“). Ursache bei chelsea: `swap_add_tinted` nahm orange-braunes Fell als „dunkleren Teil gleichen Farbtons“ zum gelben Element (362 -> 1522 px). Ein Schattenteil eines Elements behält das Farbverhältnis R:G:B und ist dunkler; Fell nicht.

**Änderung:** zusätzlich zur Farbton-Bedingung muss ein Kandidat dasselbe Farbverhältnis haben wie der Kern des Elements und darf nicht heller sein.

**Erfolg (alle vier):**
1. Die zwei Fälle oben liefern ein Ergebnis.
2. Blinde Menge 3 (`real_bench.py --first-seed 70 --seeds 4`, 96 Fälle): Fälle ohne Ausgabe höchstens so viele wie mit 1.9.16 auf derselben Menge.
3. Blinde Menge 3: innerhalb der Schwellen (V2) höchstens 2 weniger als 1.9.16 (Rauschen), verschwiegene Fehler höchstens 1 mehr.
4. `swap_bench.py` (108 synthetische Fälle, Schatten der Strähne auf dem Element = genau der Fall, für den `swap_add_tinted` da ist): mindestens 96 von 108 wie 1.9.16.

## Ergebnisse

### 04.12.2026, Versuch 1 (Farbverhältnis < 0,04, nicht heller): Kriterien bestanden, aber nicht veröffentlicht
| | 1.9.16 | Versuch 1 |
|---|---|---|
| chelsea circle 5351, china circle 5452 | kein Ergebnis | Ergebnis (china: `uncertain`, ehrlich) |
| blinde Menge 3: ohne Ausgabe | 2 | **0** |
| blinde Menge 3: innerhalb (V2) | 22 | 20 (erlaubt: -2) |
| blinde Menge 3: verschwiegen | 2 | 3 (erlaubt: +1) |
| `swap_bench.py`: innerhalb | 96 von 108 | **100 von 108** |
Alle vier Kriterien erfüllt. Menge 3 ist verbraucht. Ergebnisdatei: `real_bench_blind3_auswahl_versuch1.txt`.

### Nachtrag 04.12.2026: Grenze 0,04 -> 0,09 (vor dem Release)
Die volle Suite fand eine Nebenwirkung: `test_swap_reports_a_photon_check_for_the_shadow_it_found` (der dunklere Teil eines grünen Elements hat ein leicht anderes Farbverhältnis, Abstand 0,06; echte Schattierung ist nicht exakt multiplikativ). Fell neben Gelb liegt bei 0,15. Neue Grenze 0,09. Die Messung oben gilt für 0,04; für 0,09 wird mit denselben vier Kriterien auf der frischen blinden Menge 4 (`--first-seed 80`) neu gemessen, Bezug 1.9.16.

### 04.12.2026, Versuch 2 (0,09 + kein Kanal heller + innerhalb der konvexen Hülle): nicht bestanden
- Mit 0,09 allein lief die Auswahl in die gelbgrüne Iris neben der gelben Scheibe aus (farblich wie ein Schattenteil, nur räumlich zu trennen), deshalb die Hülle.
- Blinde Menge 4 (`--first-seed 80`): ohne Ausgabe 4 -> 0, aber innerhalb 19 -> **13** (erlaubt -2), verschwiegen 5 -> 4. `swap_bench.py`: **73** von 108 (1.9.16: 96). Kriterien 3 und 4 verfehlt.
- Ursache: Die Hülle der hellen Auswahl schneidet echte Schattenteile am Rand des Elements ab (Schatten der Strähne auf dem Element).

### Entscheidung
Drei Anläufe, keiner trägt ohne Nebenwirkung -> nicht veröffentlicht, `pixelcut.py` bleibt auf 1.9.16. Patch und Testbild (CC0) liegen in `C:\Users\borro\specs\pixelcut-p2-auswahl\`.
Nächster Ansatz (Form statt Farbe): ein Schattenteil schließt glatt an den Umriss an, die Vereinigung bleibt eine kompakte Form (Konvexitätsdefekte prüfen), statt Kandidaten vorab abzuschneiden. Blinde Menge dafür: `--first-seed 90`.
