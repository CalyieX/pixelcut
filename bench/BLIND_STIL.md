# Stil-Erkennung + Untergrund-Schatten: Kriterium, eingefroren 04.12.2026 vor der Messung

**Änderung (zwei Commits, ein Release):**
1. `swap --shape none` legt den Schatten der Strähne nur noch dann auf den Untergrund, wenn das Bild ihn dort neben der Strähne außerhalb des Elements zeigt (`swap_surface_cast`). Ursache belegt: der Foto-Pfad malte ihn ungeprüft; auf dem synthetischen Prüfstand (Foto-Fälle mit laufendem Foto-Pfad) kostete das 7 von 27 Fällen (`edge_px` 1,1 -> 2,6, dunkler Schleier neben der Strähne). Ohne diesen Schatten: 22 von 27 (1.9.16: 21), Haut 26 = 26.
2. `swap_style` nach Athitsos 1997 / Chen 2006 (Anteil exakt einfarbiger 3x3-Umgebungen ohne das Element, Zeichnung ab 0,75), Patch `C:\Users\borro\specs\pixelcut-stil-erkennung\stil-exakt-flach-04-12.patch`.

**Bezug:** 1.9.16 (`git show 6c85743:pixelcut.py`, feste Kopie außerhalb des Repos), dieselben Fälle.

**Erfolg (alle vier):**
1. `swap_bench.py` (108 synthetische Fälle): mindestens 96 innerhalb der Schwellen.
2. Blinde Menge 5 (`real_bench.py --first-seed 90 --seeds 4`, 96 Fälle): innerhalb (V2) mindestens so viele wie 1.9.16; Fälle ohne Ausgabe höchstens so viele wie 1.9.16.
3. Blinde Menge 5: verschwiegene Fehler (V2) höchstens so viele wie 1.9.16.
4. Blinde Menge 5: mehr realistische Füllungen als 1.9.16 (realistisch = `dE_low` <= 5 und `tex_ratio` 0,6-1,6, Definition aus BEFUND.md).

Zusätzlich berichtet (kein Kriterium): McNemar für „innerhalb“ und „realistisch“, gepaart auf denselben Fällen.
Durchgefallen -> nicht veröffentlichen, Patch nach `C:\Users\borro\specs\pixelcut-stil-erkennung\` sichern, hier und in STAND.md dokumentieren. Die Kriterien oben werden nicht nachträglich geändert. Menge 90 ist danach verbraucht (nächste: `--first-seed 100`).

## Ergebnisse

### 04.12.2026, Kandidat = 411504f (Untergrund-Schatten) + Stil-Erkennung: bestanden -> 1.9.17
| | 1.9.16 | Kandidat |
|---|---|---|
| `swap_bench.py`: innerhalb | 96 von 108 | **97 von 108** (skin 26, photo 22, anime 24, flat 25) |
| blinde Menge 5: innerhalb (V2) | 15 | 15 |
| blinde Menge 5: ohne Ausgabe | 0 | 0 |
| blinde Menge 5: verschwiegen (V2) | 7 | **5** |
| blinde Menge 5: realistisch | 35 | **36** |
- Kriterien 1-4 erfüllt.
- Gepaart: innerhalb nur 1.9.16 2 (flower 5690 heart/circle), nur Kandidat 2 (brick 5191, 5192), McNemar p = 1,0; realistisch 2 gegen 3, p = 1,0. Ehrlich gelesen: auf echten Fotos neutral bis leicht besser, der messbare Gewinn ist der verschwiegene Fehler weniger und der Foto-Pfad, der jetzt überhaupt läuft (Voraussetzung für PatchMatch).
- Ergebnisdateien: `real_bench_blind5_1.9.16.json`, `real_bench_blind5_1.9.17.json`. Menge 90 verbraucht; nächste `--first-seed 100`.
