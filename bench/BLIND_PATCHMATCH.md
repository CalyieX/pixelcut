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

### 04.12.2026, PatchMatch-Adapter (Patch `C:\Users\borro\specs\pixelcut-stil-erkennung\patchmatch-adapter-04-12.patch`): nicht bestanden
| | 1.9.17 | PatchMatch |
|---|---|---|
| `swap_bench.py`: innerhalb | 97 von 108 | 96 von 108 (skin heart r14 s1006 kippt auf `residual`) |
| blinde Menge 6 (Maßstab 3): realistisch | 14 | **32** (nur PatchMatch 18, nur 1.9.17 0, p < 0,001) |
| blinde Menge 6: innerhalb (V2) | 9 | **14** (6 gegen 1, p = 0,125) |
| blinde Menge 6: ohne Ausgabe | 7 | 7 |
| blinde Menge 6: verschwiegen (V2) | 1 | **2** |
- Kriterien 1, 2, 3 erfüllt, **Kriterium 4 verfehlt** (verschwiegen 1 -> 2) -> nicht veröffentlicht.
- Neuer verschwiegener Fall rocket heart 6203: am Rand des Gittermasts bleiben 35 Pixel falsch (Bild `patchmatch_rocket_6203_verschwiegen.png` im specs-Ordner). Mit Telea meldete das Urteil denselben Fall „uncertain“ (Schmier-Fleck), mit PatchMatch „ok“: die Schmier-Prüfung des Urteils ist auf glatte Füllungen abgestimmt und wird bei echter Textur blind.
- Nebenbefund: bei Maßstab 3 liefern 7 von 96 Fällen keine Ausgabe (Auswahl läuft aus, P2), in beiden Ständen gleich.
- Nächster Versuch: Urteil für Texturfüllungen nachziehen (Fehlerprüfung, die nicht auf Glätte beruht, z. B. Kanten, die am Lochrand abbrechen, gegen die Umgebung), dann PatchMatch erneut auf frischer blinder Menge (`--first-seed 110`). Menge 100 ist verbraucht.
