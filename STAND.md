# pixelcut – Stand

Stand: 03.12.2026 (Betreuungs-Sitzung)

## Version
| lokal (`pyproject.toml`, `pixelcut.py`) | GitHub-Tag | PyPI | Skill `~/.claude/skills/pixelcut` |
|---|---|---|---|
| 1.9.16 | v1.9.16 | 1.9.16 | 1.9.16 |

CI: der rote `tests`-Lauf zu v1.9.15 war der WebKit-Job (macOS-Runner nicht zugeteilt, Kapazität), kein Testfehler; nach Neustart grün.

Synthetischer Prüfstand (`bench/swap_bench.py`, 108 Fälle): 96 innerhalb der Schwellen (1.9.15 und 1.9.16 identisch). Die Zahl 51 von 72 im README stammt aus einer älteren Bench-Konfiguration.

## Erledigt in diesem Durchgang
- **1.9.16: Urteil erkennt abgeschnittene Linien/Kanten** (Fuge, Ader, Blütenrand läuft unter dem Element durch und endet nach der Heilung am Rand). Blinde Menge (vorab eingefroren, `bench/BLIND_URTEIL.md`): verschwiegene Fehler 10 -> 5 von 96, Fehlalarme 8 -> 10. Ein erster Anlauf ist auf der ersten blinden Menge durchgefallen und wurde an der Ursache (Schwelle) korrigiert.
- Verworfen: Texturprüfung richtig messen (trennt nicht, jede Heilung ist glatter als ein Foto).

## Offen (wichtigstes zuerst)
1. **Restliche verschwiegene Fehler im Urteil** (5 von 96 auf Echtfotos): kleine Farbabweichungen in feiner Struktur (Fell, Kies, Netzhaut) und eine Strähne, die im dunklen Grund ihre Form verliert. Nächste blinde Menge: `--first-seed 70`.
2. `swap` verweigert bei 2 von 96 Echtfoto-Fällen („Farbe deckt mehr als ein Viertel des Bilds“): die automatische Auswahl läuft in den Hintergrund (Katze, China). Ehrliche Fehlermeldung, aber kein Ergebnis.
3. Stil-Erkennung: kleine Foto-Ausschnitte mit eingesetzter Form werden oft als „drawing“ eingeordnet (Gras, Blume, Netzhaut) und dann hart gefüllt.
4. **Ebene 3 explizit** (Ebenenlogik): Schatten höherer Ebenen auf der Fläche erkennen und beim Tausch übernehmen, statt nur Strähne→Karo.
5. **Wandschatten** (Ebene 5) fehlt.
6. Heilung auf stark strukturierten Fotos (Gras, Kies, Kaffee) ist brauchbar, aber nicht pixelgenau (23 von 96 innerhalb der Schwellen, blinde Menge).
7. Dünne Strähne über dem Element: Haar-Matting/Segmentierung fehlt; mehrere sich kreuzende Strähnen werden nicht sicher erkannt.
