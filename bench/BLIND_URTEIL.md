# Blinde Prüfmenge für das swap-Urteil (eingefroren 03.12.2026, vor jeder Messung)

**Zweck:** Änderungen am Urteil (`swap_verdict`) nicht auf denselben Fällen bewerten, an denen sie entwickelt wurden.

- **Entwicklungsmenge:** `py real_bench.py --seeds 2` (Ziehungen 0-1, bekannt seit 17.11.2026; mit den inzwischen verfügbaren Fotos `brick`, `cat`, `lily` 48 Fälle).
- **Blinde Menge:** `py real_bench.py --first-seed 50 --seeds 4` (Ziehungen 50-53; 12 Fotos x 4 x 2 Formen = 96 Fälle, die Zahl 88 im ersten Entwurf war mit 11 Fotos gerechnet). Wird erst angesehen, wenn die Änderung auf der Entwicklungsmenge fertig ist; einmal benutzt, ist sie verbraucht (nächste: `--first-seed 60`).
- **Zählung:** V2-Auswertung (Residuum mit 6 px Toleranz, wie in `real_bench.py` deklariert). „Verschwiegen“ = Fall fällt durch, Urteil sagt `ok`. „Fehlalarm“ = Fall besteht, Urteil sagt `uncertain`.

**Erfolg einer Urteils-Änderung (alle drei):**
1. Blinde Menge: verschwiegene Fälle höchstens halb so viele wie mit 1.9.15 (bei 1.9.15 = 0 oder 1: keine Verschlechterung).
2. Blinde Menge: Fehlalarme steigen um höchstens 3 Fälle.
3. Synthetischer Prüfstand (`swap_bench.py`): Zahl der Fälle innerhalb der Schwellen unverändert (das Urteil ändert keine Pixel), deterministisch.

Ergebnisse unten mit Datum nachtragen; die Kriterien oben werden nicht nachträglich geändert.

## Ergebnisse

### 03.12.2026, 1.9.15 als Ausgangspunkt
- Entwicklungsmenge: 48 Fälle, 9 innerhalb (V2), **8 verschwiegen**, 1 Fehlalarm. (Die 2 verschwiegenen aus dem README vom 17.11. galten für 44 Fälle mit 11 Fotos und 1.9.12.)
- Blinde Menge: 96 Fälle, 24 innerhalb (V2), **3 verschwiegen**.

### Entwicklung (nur Entwicklungsmenge)
- Ursache A (brick, retina, flower): Fugen, Adern, Blütenränder laufen unter dem Element durch und enden nach der Heilung am Lochrand. Das Urteil prüfte nur Linien, die im Original sichtbar im Element lagen. Neue Prüfung `swap_lines_cut`: 8 -> 4 verschwiegen, Fehlalarme 1 -> 2.
- Ursache B (grass): die Texturprüfung maß die Füllung auf `zone & ~occ`, also mit dem Rand der stehengebliebenen Strähne und dem unberührten Rand (Streuung 14,2 statt 2,2). Richtig gemessen (`picked` ohne Strähne) trennt das Maß aber nicht: bestandene Fälle 0,05-0,17, verschwiegene 0,08-0,43, jede Heilung ist glatter als ein Foto. Mit der korrigierten Messung wären alle 9 bestandenen Fälle Fehlalarme. **Verworfen**, die alte Prüfung bleibt unverändert.

### Blinde Menge 1 (Ziehungen 50-53), 03.12.2026: nicht bestanden
- Mit `swap_lines_cut` (Schwelle 1,5 x 90-%-Wert der Umgebung): 3 -> 3 verschwiegen, Fehlalarme 6 -> 6. Die Prüfung hat auf keinem einzigen Fall angeschlagen. Kriterium 1 verfehlt.
- Ursache (danach untersucht, Menge damit verbraucht): in einer Ziegelwand sind die Fugen selbst der 90-%-Wert der Umgebung; Schwelle 87, Fugen 52 -> unsichtbar. Neu: Schwelle 3 x Median der Umgebung (Ziegelfall: 9; erkennt beide abgeschnittenen Fugen, 52 außen gegen 2 innen).
- Nächste blinde Menge: `--first-seed 60 --seeds 4` (96 Fälle), gleiche drei Kriterien, Bezug 1.9.15 auf derselben Menge.

### Blinde Menge 2 (Ziehungen 60-63), 03.12.2026: bestanden -> 1.9.16
| | 1.9.15 | 1.9.16 |
|---|---|---|
| innerhalb der Schwellen (V2) | 23 von 96 | 23 von 96 (dieselben Fälle, das Urteil ändert keine Pixel) |
| verschwiegen | 10 | **5** |
| Fehlalarme (bestanden, aber `uncertain`) | 8 | 10 |
- Kriterium 1: 5 <= 10/2 erfüllt. Kriterium 2: +2 <= 3 erfüllt. Kriterium 3: siehe `swap_bench.py`-Lauf unten.
- Neu erkannt: alle 5 verschwiegenen Ziegel-Fälle. Neue Fehlalarme: brick heart 5160, china circle 5463.
- Weiter verschwiegen: cat circle 5261, gravel circle 5860, retina heart 6061, retina heart/circle 6063 (feine Struktur, kleine Farbabweichungen; Strähne verliert im dunklen Grund die Form).
- Entwicklungsmenge zum Vergleich: 8 -> 2 verschwiegen, Fehlalarme 1 -> 3.
- Diese Menge ist verbraucht; nächste blinde: `--first-seed 70 --seeds 4`.
- Kriterium 3: `swap_bench.py` (108 synthetische Fälle) mit 1.9.15 und 1.9.16: Ergebnis-JSON identisch, 96 von 108 innerhalb der Schwellen. Erfüllt.
