# PatchMatch als Heil-Adapter im Foto-Pfad: Kriterium, eingefroren 04.12.2026 vor der Messung

**Änderung:** `heal_patchmatch` (pypatchmatch 2.2.0, MIT; Einbindung nach InvokeAI `infill_methods/patchmatch.py`, Apache-2.0: einmal laden, Verfügbarkeit prüfen, `patch_size=3`, ohne Paket unverändert weiter) ersetzt im Foto-Pfad die Telea-Füllung der endgültigen Heilung (`swap_remove`/`draw`, nicht die Analyse-Heilungen). Zeichnungen und Rechner ohne das Paket: wie 1.9.17.

**Bezug:** 1.9.17 (feste Kopie außerhalb des Repos), dieselben Fälle.

**Erfolg (alle fünf):**
1. `swap_bench.py` (108 synthetische Fälle): mindestens 96 innerhalb der Schwellen.
2. Blinde Menge 6 (`real_bench.py --first-seed 100 --seeds 4 --scale 3`, 96 Fälle): realistische Füllungen (`dE_low` <= 5 und `tex_ratio` 0,6-1,6) gepaart klar häufiger: Fälle „nur PatchMatch realistisch“ minus „nur 1.9.17 realistisch“ mindestens 6.
3. Blinde Menge 6: innerhalb (V2) höchstens 2 weniger als 1.9.17.
4. Blinde Menge 6: verschwiegene Fehler (V2) und Fälle ohne Ausgabe höchstens so viele wie 1.9.17.
5. Volle Suite grün (auch ohne installiertes pypatchmatch, d. h. Fallback getestet).

Durchgefallen -> nicht veröffentlichen, Patch nach `C:\Users\borro\specs\pixelcut-stil-erkennung\` sichern, hier und in STAND.md dokumentieren. Kriterien werden nicht nachträglich geändert. Menge 100 ist danach verbraucht (nächste: 110).

## Ergebnisse
