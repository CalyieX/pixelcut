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
